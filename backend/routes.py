
from flask import Blueprint, request, jsonify, Response, current_app, session, send_file
from datetime import datetime, timezone
import json
import hashlib
import math
import hmac
import csv
import io

from backend.database import get_db_connection
from backend.security import sign_data, verify_signature
from backend.clustering import cluster_pothole_reports
from backend.pdi import calculate_pdi
from pathlib import Path
from backend.photo_utils import process_uploaded_photo


api = Blueprint("api", __name__, url_prefix="/api")


# --------------------------------------------------
# MUNICIPAL API ACCESS CONTROL
# --------------------------------------------------

@api.before_request
def require_municipal_employee():

    # Allow browser CORS preflight requests.
    if request.method == "OPTIONS":
        return None

    # These endpoints must remain public for mobile users
    # and the existing ML integration.
    public_endpoints = {
    "api.create_report",
    "api.analyze_mobile_demo",
    "api.submit_sensor_reading",
    "api.upload_road_photo"
}

    if request.endpoint in public_endpoints:
        return None

    employee_id = session.get("employee_id")

    if not employee_id:
        return jsonify({
            "success": False,
            "message": "Municipal employee login required."
        }), 401

    # Confirm that the account still exists and is active.
    connection = get_db_connection()

    try:
        employee = connection.execute(
            """
            SELECT is_active
            FROM municipal_employees
            WHERE employee_id = ?
            """,
            (employee_id,)
        ).fetchone()
    finally:
        connection.close()

    if employee is None or not employee["is_active"]:
        session.clear()

        return jsonify({
            "success": False,
            "message": "Your employee session is no longer valid."
        }), 401

    return None



# --------------------------------------------------
# 1. COMMON HELPER FUNCTIONS
# --------------------------------------------------

def serialize_report_data(report_data):
    return json.dumps(
        report_data,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False
    )


def calculate_report_hash(report):
    report_data = {
        "device_id": report["device_id"],
        "timestamp": report["timestamp"],
        "latitude": report["latitude"],
        "longitude": report["longitude"],
        "event_type": report["event_type"],
        "confidence": report["confidence"],
        "source": report["source"],
        "acceleration_magnitude": report["acceleration_magnitude"],
        "peak_acceleration": report["peak_acceleration"],
        "gyroscope_magnitude": report["gyroscope_magnitude"]
    }

    canonical_data = serialize_report_data(report_data)

    return hashlib.sha256(
        canonical_data.encode("utf-8")
    ).hexdigest()


def build_report_query():
    """Build a safely parameterized report query with filters."""

    query = "SELECT * FROM road_reports WHERE 1=1"
    parameters = []

    event_type = request.args.get("event_type")

    if event_type:
        if event_type not in ["normal", "speed_breaker", "pothole"]:
            return None, None, "Invalid event_type filter"

        query += " AND event_type = ?"
        parameters.append(event_type)

    source = request.args.get("source")

    if source:
        if source not in ["live", "simulation"]:
            return None, None, "Invalid source filter"

        query += " AND source = ?"
        parameters.append(source)

    severity = request.args.get("severity")

    if severity:
        if severity not in ["low", "medium", "high"]:
            return None, None, "Invalid severity filter"

        query += " AND severity_level = ?"
        parameters.append(severity)

    return query, parameters, None


def csv_safe_text(value):
    """Protect text cells from spreadsheet formula injection."""

    if isinstance(value, str) and value.startswith(
        ("=", "+", "-", "@", "\t", "\r")
    ):
        return "'" + value

    return value


# --------------------------------------------------
# 2. SUBMIT A NEW ROAD REPORT WITH PDI
# --------------------------------------------------

@api.route("/reports", methods=["POST"])
def create_report():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "success": False,
            "error": {
                "code": "INVALID_JSON",
                "message": "A valid JSON object is required"
            }
        }), 400

    required_fields = [
        "device_id",
        "timestamp",
        "latitude",
        "longitude",
        "event_type",
        "confidence",
        "source"
    ]

    for field in required_fields:
        if field not in data or data[field] is None:
            return jsonify({
                "success": False,
                "error": {
                    "code": "VALIDATION_ERROR",
                    "message": f"Missing required field: {field}"
                }
            }), 400

    try:
        device_id = data["device_id"]

        if not isinstance(device_id, str) or not device_id.strip():
            raise ValueError("device_id must be a non-empty string")

        timestamp = data["timestamp"]

        if not isinstance(timestamp, str):
            raise ValueError("timestamp must be a string")

        parsed_time = datetime.fromisoformat(
            timestamp.replace("Z", "+00:00")
        )

        if parsed_time.tzinfo is None:
            raise ValueError("timestamp must include a timezone")

        latitude = float(data["latitude"])
        longitude = float(data["longitude"])
        confidence = float(data["confidence"])

        if not math.isfinite(latitude) or not -90 <= latitude <= 90:
            raise ValueError("Invalid latitude")

        if not math.isfinite(longitude) or not -180 <= longitude <= 180:
            raise ValueError("Invalid longitude")

        if not math.isfinite(confidence) or not 0 <= confidence <= 1:
            raise ValueError("Confidence must be between 0 and 1")

        event_type = data["event_type"]

        if event_type not in ["normal", "speed_breaker", "pothole"]:
            raise ValueError("Invalid event_type")

        source = data["source"]

        if source not in ["live", "simulation"]:
            raise ValueError("Invalid source")

        sensor_values = {}

        for field in [
            "acceleration_magnitude",
            "peak_acceleration",
            "gyroscope_magnitude"
        ]:
            value = data.get(field)

            if value is not None:
                value = float(value)

                if not math.isfinite(value):
                    raise ValueError(f"{field} must be finite")

                if value < 0:
                    raise ValueError(f"{field} cannot be negative")

            sensor_values[field] = value

        report_data = {
            "device_id": device_id.strip(),
            "timestamp": timestamp,
            "latitude": latitude,
            "longitude": longitude,
            "event_type": event_type,
            "confidence": confidence,
            "source": source,
            **sensor_values
        }

        # Calculate PDI only for pothole reports
        # when all three sensor measurements are available.
        pdi_result = None

        if event_type == "pothole":
            required_sensor_values = [
                sensor_values["acceleration_magnitude"],
                sensor_values["peak_acceleration"],
                sensor_values["gyroscope_magnitude"]
            ]

            if all(value is not None for value in required_sensor_values):
                pdi_result = calculate_pdi(
                    acceleration_magnitude=sensor_values[
                        "acceleration_magnitude"
                    ],
                    peak_acceleration=sensor_values[
                        "peak_acceleration"
                    ],
                    gyroscope_magnitude=sensor_values[
                        "gyroscope_magnitude"
                    ]
                )

        canonical_data = serialize_report_data(report_data)

    except (ValueError, TypeError, OverflowError) as error:
        return jsonify({
            "success": False,
            "error": {
                "code": "VALIDATION_ERROR",
                "message": str(error)
            }
        }), 400

    # Generate SHA-256 integrity hash
    integrity_hash = hashlib.sha256(
        canonical_data.encode("utf-8")
    ).hexdigest()

    # Generate RSA digital signature
    try:
        digital_signature = sign_data(canonical_data)

    except (FileNotFoundError, RuntimeError, ValueError):
        return jsonify({
            "success": False,
            "error": {
                "code": "SIGNING_ERROR",
                "message": "Unable to sign road report"
            }
        }), 500

    connection = get_db_connection()

    try:
        cursor = connection.execute("""
            INSERT INTO road_reports (
                device_id,
                timestamp,
                latitude,
                longitude,
                acceleration_magnitude,
                peak_acceleration,
                gyroscope_magnitude,
                event_type,
                confidence,
                source,
                severity_score,
                severity_level,
                integrity_hash,
                digital_signature
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            device_id.strip(),
            timestamp,
            latitude,
            longitude,
            sensor_values["acceleration_magnitude"],
            sensor_values["peak_acceleration"],
            sensor_values["gyroscope_magnitude"],
            event_type,
            confidence,
            source,
            pdi_result["pdi"] if pdi_result else None,
            pdi_result["severity"] if pdi_result else None,
            integrity_hash,
            digital_signature
        ))

        connection.commit()
        report_id = cursor.lastrowid

    finally:
        connection.close()

    return jsonify({
        "success": True,
        "message": "Road report submitted successfully",
        "data": {
            "report_id": report_id,
            "verification_status": "pending",
            "integrity_hash": integrity_hash,
            "digital_signature_generated": True,
            "pdi": pdi_result["pdi"] if pdi_result else None,
            "severity": pdi_result["severity"] if pdi_result else None
        }
    }), 201



@api.route("/mobile-demo/analyze", methods=["POST"])
def analyze_mobile_demo():
    """Run a clearly labelled synthetic ML demonstration."""

    from sensor_ml.predict_event import predict_event

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "success": False,
            "message": "A valid JSON object is required"
        }), 400

    # These are synthetic demonstration values.
    # They are not measurements from the user's phone.
    demo_readings = {
        "normal": {
            "acceleration": 10.0,
            "peak_acceleration": 11.0,
            "gyroscope": 0.3
        },
        "speed_breaker": {
            "acceleration": 13.0,
            "peak_acceleration": 15.0,
            "gyroscope": 0.8
        },
        "pothole": {
            "acceleration": 17.0,
            "peak_acceleration": 21.0,
            "gyroscope": 1.5
        }
    }

    demo_type = data.get("demo_type", "pothole")

    if demo_type not in demo_readings:
        return jsonify({
            "success": False,
            "message": "Invalid demonstration type"
        }), 400

    reading = demo_readings[demo_type]

    try:
        prediction = predict_event(
            acceleration=reading["acceleration"],
            peak_acceleration=reading["peak_acceleration"],
            gyroscope=reading["gyroscope"]
        )

    except (FileNotFoundError, ValueError, RuntimeError) as error:
        return jsonify({
            "success": False,
            "message": f"ML prediction failed: {str(error)}"
        }), 500

    if prediction["event_type"] == "normal":
        return jsonify({
            "success": True,
            "message": "The model classified this demonstration as normal. No road report was created.",
            "prediction": prediction,
            "report_created": False,
            "source": "simulation"
        }), 200

    latitude = data.get("latitude")
    longitude = data.get("longitude")

    if latitude is None or longitude is None:
        return jsonify({
            "success": False,
            "message": "GPS coordinates are required to create a demonstration report."
        }), 400

    report_payload = {
        "device_id": "ROADWATCH-MOBILE-DEMO",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "latitude": latitude,
        "longitude": longitude,
        "acceleration_magnitude": reading["acceleration"],
        "peak_acceleration": reading["peak_acceleration"],
        "gyroscope_magnitude": reading["gyroscope"],
        "event_type": prediction["event_type"],
        "confidence": prediction["confidence"],
        "source": "simulation"
    }

        # Reuse the existing report creation logic.
    # This also performs validation, PDI, hashing and signing.
    with current_app.test_request_context(
        "/api/reports",
        method="POST",
        json=report_payload
    ):
        response, status_code = create_report()

    if status_code != 201:
        return response, status_code

    report_result = response.get_json()

    return jsonify({
        "success": True,
        "message": "Synthetic ML demonstration completed and report created.",
        "source": "simulation",
        "prediction": prediction,
        "report_created": True,
        "report": report_result["data"]
    }), 201


# --------------------------------------------------
# 3. GET ALL REPORTS WITH FILTERS
# --------------------------------------------------

@api.route("/reports", methods=["GET"])
def get_reports():

    query, parameters, error = build_report_query()

    if error:
        return jsonify({
            "success": False,
            "error": {
                "code": "VALIDATION_ERROR",
                "message": error
            }
        }), 400

    query += " ORDER BY report_id DESC"

    connection = get_db_connection()

    try:
        rows = connection.execute(
            query, parameters
        ).fetchall()

        return jsonify({
            "success": True,
            "count": len(rows),
            "data": [dict(row) for row in rows]
        }), 200

    finally:
        connection.close()


# --------------------------------------------------
# 4. GET ONE REPORT
# --------------------------------------------------

@api.route("/reports/<int:report_id>", methods=["GET"])
def get_report(report_id):

    connection = get_db_connection()

    try:
        report = connection.execute(
            "SELECT * FROM road_reports WHERE report_id = ?",
            (report_id,)
        ).fetchone()

        if report is None:
            return jsonify({
                "success": False,
                "error": {
                    "code": "NOT_FOUND",
                    "message": "Road report not found"
                }
            }), 404

        return jsonify({
            "success": True,
            "data": dict(report)
        }), 200

    finally:
        connection.close()


# --------------------------------------------------
# 5. VERIFY SHA-256 AND RSA DIGITAL SIGNATURE
# --------------------------------------------------

@api.route("/reports/<int:report_id>/verify", methods=["GET"])
def verify_report(report_id):

    connection = get_db_connection()

    try:
        report = connection.execute(
            "SELECT * FROM road_reports WHERE report_id = ?",
            (report_id,)
        ).fetchone()

        if report is None:
            return jsonify({
                "success": False,
                "error": {
                    "code": "NOT_FOUND",
                    "message": "Road report not found"
                }
            }), 404

        stored_hash = report["integrity_hash"]
        stored_signature = report["digital_signature"]

        calculated_hash = calculate_report_hash(report)

        hash_valid = (
            stored_hash is not None
            and hmac.compare_digest(
                stored_hash,
                calculated_hash
            )
        )

        report_data = {
            "device_id": report["device_id"],
            "timestamp": report["timestamp"],
            "latitude": report["latitude"],
            "longitude": report["longitude"],
            "event_type": report["event_type"],
            "confidence": report["confidence"],
            "source": report["source"],
            "acceleration_magnitude": report["acceleration_magnitude"],
            "peak_acceleration": report["peak_acceleration"],
            "gyroscope_magnitude": report["gyroscope_magnitude"]
        }

        canonical_data = serialize_report_data(report_data)

        signature_valid = (
            stored_signature is not None
            and verify_signature(
                canonical_data,
                stored_signature
            )
        )

        is_valid = hash_valid and signature_valid

        return jsonify({
            "success": True,
            "data": {
                "report_id": report_id,
                "hash_valid": hash_valid,
                "signature_valid": signature_valid,
                "integrity_valid": is_valid,
                "verification_status": (
                    "verified" if is_valid else "tampered"
                )
            }
        }), 200

    finally:
        connection.close()

# --------------------------------------------------
# 5A. REUSABLE REPORT INTEGRITY CHECK
# --------------------------------------------------

def verify_report_integrity(report_id):

    connection = get_db_connection()

    try:
        report = connection.execute(
            "SELECT * FROM road_reports WHERE report_id = ?",
            (report_id,)
        ).fetchone()

        if report is None:
            return False

        stored_hash = report["integrity_hash"]
        stored_signature = report["digital_signature"]

        if not stored_hash or not stored_signature:
            return False

        calculated_hash = calculate_report_hash(report)

        hash_valid = hmac.compare_digest(
            stored_hash,
            calculated_hash
        )

        report_data = {
            "device_id": report["device_id"],
            "timestamp": report["timestamp"],
            "latitude": report["latitude"],
            "longitude": report["longitude"],
            "event_type": report["event_type"],
            "confidence": report["confidence"],
            "source": report["source"],
            "acceleration_magnitude": report["acceleration_magnitude"],
            "peak_acceleration": report["peak_acceleration"],
            "gyroscope_magnitude": report["gyroscope_magnitude"]
        }

        canonical_data = serialize_report_data(report_data)

        signature_valid = verify_signature(
            canonical_data,
            stored_signature
        )

        return hash_valid and signature_valid

    finally:
        connection.close()


# --------------------------------------------------
# 5B. DATA INTEGRITY SUMMARY API
# --------------------------------------------------

@api.route("/integrity/summary", methods=["GET"])
def integrity_summary():

    connection = get_db_connection()

    try:
        reports = connection.execute("""
            SELECT report_id, integrity_hash, digital_signature
            FROM road_reports
            ORDER BY report_id DESC
        """).fetchall()

        total = len(reports)
        signed = 0
        verified = 0
        tampered = 0
        pending = 0

        for report in reports:

            if not report["integrity_hash"] or not report["digital_signature"]:
                pending += 1
                continue

            signed += 1

            if verify_report_integrity(report["report_id"]):
                verified += 1
            else:
                tampered += 1

        return jsonify({
            "success": True,
            "data": {
                "total_reports": total,
                "signed_reports": signed,
                "verified_reports": verified,
                "tampered_reports": tampered,
                "pending_reports": pending
            }
        }), 200

    finally:
        connection.close()


# --------------------------------------------------
# 6. ANALYTICS SUMMARY
# --------------------------------------------------

@api.route("/analytics/summary", methods=["GET"])
def analytics_summary():

    connection = get_db_connection()

    try:
        total = connection.execute("""
            SELECT COUNT(*) AS total
            FROM road_reports
        """).fetchone()["total"]

        event_counts = connection.execute("""
            SELECT event_type, COUNT(*) AS count
            FROM road_reports
            GROUP BY event_type
        """).fetchall()

        source_counts = connection.execute("""
            SELECT source, COUNT(*) AS count
            FROM road_reports
            GROUP BY source
        """).fetchall()

        severity_counts = connection.execute("""
            SELECT severity_level, COUNT(*) AS count
            FROM road_reports
            GROUP BY severity_level
        """).fetchall()

        events = {
            "normal": 0,
            "speed_breaker": 0,
            "pothole": 0
        }

        for row in event_counts:
            events[row["event_type"]] = row["count"]

        sources = {
            "live": 0,
            "simulation": 0
        }

        for row in source_counts:
            sources[row["source"]] = row["count"]

        severity = {
            "low": 0,
            "medium": 0,
            "high": 0,
            "unassigned": 0
        }

        for row in severity_counts:
            level = row["severity_level"]

            if level is None:
                severity["unassigned"] = row["count"]
            elif level in severity:
                severity[level] = row["count"]

        return jsonify({
            "success": True,
            "data": {
                "total_reports": total,
                "event_counts": events,
                "source_counts": sources,
                "severity_counts": severity,
                "pdi_assigned_reports": (
                    total - severity["unassigned"]
                )
            }
        }), 200

    finally:
        connection.close()


# --------------------------------------------------
# 7. SEVERITY DISTRIBUTION
# --------------------------------------------------

@api.route("/analytics/severity", methods=["GET"])
def severity_analytics():

    connection = get_db_connection()

    try:
        rows = connection.execute("""
            SELECT severity_level, COUNT(*) AS count
            FROM road_reports
            GROUP BY severity_level
        """).fetchall()

        distribution = {
            "low": 0,
            "medium": 0,
            "high": 0,
            "unassigned": 0
        }

        for row in rows:
            level = row["severity_level"]

            if level is None:
                distribution["unassigned"] = row["count"]
            elif level in distribution:
                distribution[level] = row["count"]

        total = sum(distribution.values())

        return jsonify({
            "success": True,
            "data": {
                "total_reports": total,
                "severity_distribution": distribution
            }
        }), 200

    finally:
        connection.close()


# --------------------------------------------------
# 8. EXPORT REPORTS AS CSV
# --------------------------------------------------

@api.route("/reports/export", methods=["GET"])
def export_reports():

    query, parameters, error = build_report_query()

    if error:
        return jsonify({
            "success": False,
            "error": {
                "code": "VALIDATION_ERROR",
                "message": error
            }
        }), 400

    query += " ORDER BY report_id DESC"

    connection = get_db_connection()

    try:
        rows = connection.execute(
            query, parameters
        ).fetchall()

        output = io.StringIO()

        columns = [
            "report_id",
            "device_id",
            "timestamp",
            "latitude",
            "longitude",
            "acceleration_magnitude",
            "peak_acceleration",
            "gyroscope_magnitude",
            "event_type",
            "confidence",
            "source",
            "severity_score",
            "severity_level",
            "verification_status",
            "integrity_hash"
        ]

        writer = csv.DictWriter(
            output,
            fieldnames=columns,
            extrasaction="ignore"
        )

        writer.writeheader()

        for row in rows:
            report = dict(row)

            for field in [
                "device_id",
                "timestamp",
                "event_type",
                "source",
                "severity_level",
                "verification_status",
                "integrity_hash"
            ]:
                report[field] = csv_safe_text(report.get(field))

            writer.writerow(report)

        csv_content = "\ufeff" + output.getvalue()

        return Response(
            csv_content,
            mimetype="text/csv; charset=utf-8",
            headers={
                "Content-Disposition":
                    "attachment; filename=roadwatch_reports.csv"
            }
        )

    finally:
        connection.close()


# --------------------------------------------------
# 9. DBSCAN CLUSTERING
# --------------------------------------------------

@api.route("/clusters", methods=["GET"])
def get_clusters():

    connection = get_db_connection()

    try:
        reports = connection.execute("""
            SELECT
                report_id,
                device_id,
                timestamp,
                latitude,
                longitude,
                event_type,
                confidence,
                source
            FROM road_reports
            WHERE event_type = 'pothole'
            ORDER BY report_id ASC
        """).fetchall()

        result = cluster_pothole_reports(
            reports,
            eps_meters=50,
            min_samples=2
        )

        return jsonify({
            "success": True,
            "data": result
        }), 200

    finally:
        connection.close()


# --------------------------------------------------
# 9. ANDROID SENSOR READING APIs
# --------------------------------------------------

@api.route("/sensor-readings", methods=["POST"])
def submit_sensor_reading():
    """Validate and store one raw Android sensor reading."""

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "success": False,
            "message": "A valid JSON object is required"
        }), 400

    required_fields = [
        "device_id",
        "timestamp",
        "acceleration_unit",
        "gyroscope_unit"
    ]

    missing_fields = [
        field for field in required_fields
        if field not in data or data[field] in (None, "")
    ]

    if missing_fields:
        return jsonify({
            "success": False,
            "message": "Missing required fields",
            "fields": missing_fields
        }), 400

    device_id = data["device_id"]

    if not isinstance(device_id, str) or not device_id.strip():
        return jsonify({
            "success": False,
            "message": "device_id must be a non-empty string"
        }), 400

    if len(device_id) > 100:
        return jsonify({
            "success": False,
            "message": "device_id is too long"
        }), 400

    timestamp = data["timestamp"]

    if not isinstance(timestamp, str):
        return jsonify({
            "success": False,
            "message": "timestamp must be an ISO 8601 string"
        }), 400

    try:
        datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
    except ValueError:
        return jsonify({
            "success": False,
            "message": "Invalid timestamp"
        }), 400

    if data["acceleration_unit"] != "m/s^2":
        return jsonify({
            "success": False,
            "message": "Unsupported acceleration unit"
        }), 400

    if data["gyroscope_unit"] != "degrees/second":
        return jsonify({
            "success": False,
            "message": "Unsupported gyroscope unit"
        }), 400

    numeric_fields = [
        "latitude",
        "longitude",
        "gps_accuracy",
        "acceleration_x",
        "acceleration_y",
        "acceleration_z",
        "acceleration_magnitude",
        "peak_acceleration",
        "gyroscope_alpha",
        "gyroscope_beta",
        "gyroscope_gamma",
        "gyroscope_magnitude",
        "sampling_interval_ms"
    ]

    numeric_values = {}

    for field in numeric_fields:
        value = data.get(field)

        if value is None or value == "":
            numeric_values[field] = None
            continue

        if isinstance(value, bool):
            return jsonify({
                "success": False,
                "message": f"{field} must be numeric"
            }), 400

        try:
            number = float(value)
        except (TypeError, ValueError):
            return jsonify({
                "success": False,
                "message": f"{field} must be numeric"
            }), 400

        if not math.isfinite(number):
            return jsonify({
                "success": False,
                "message": f"{field} must be finite"
            }), 400

        numeric_values[field] = number

    latitude = numeric_values["latitude"]
    longitude = numeric_values["longitude"]

    if latitude is not None and not -90 <= latitude <= 90:
        return jsonify({
            "success": False,
            "message": "Invalid latitude"
        }), 400

    if longitude is not None and not -180 <= longitude <= 180:
        return jsonify({
            "success": False,
            "message": "Invalid longitude"
        }), 400

    for field in [
        "gps_accuracy",
        "acceleration_magnitude",
        "peak_acceleration",
        "gyroscope_magnitude"
    ]:
        value = numeric_values[field]

        if value is not None and value < 0:
            return jsonify({
                "success": False,
                "message": f"{field} cannot be negative"
            }), 400

    interval = numeric_values["sampling_interval_ms"]

    if interval is not None:
        if interval <= 0 or not interval.is_integer():
            return jsonify({
                "success": False,
                "message": "sampling_interval_ms must be a positive integer"
            }), 400

    allowed_acceleration_sources = [
        "acceleration_excluding_gravity",
        "acceleration_including_gravity",
        "unavailable"
    ]

    acceleration_source = data.get("acceleration_source")

    if (
        acceleration_source is not None
        and acceleration_source not in allowed_acceleration_sources
    ):
        return jsonify({
            "success": False,
            "message": "Invalid acceleration_source"
        }), 400

    allowed_holding_methods = [
        "handheld",
        "pocket",
        "secure_vehicle_mount",
        "other"
    ]

    holding_method = data.get("holding_method")

    if (
        holding_method is not None
        and holding_method not in allowed_holding_methods
    ):
        return jsonify({
            "success": False,
            "message": "Invalid holding_method"
        }), 400

    allowed_activities = [
        "stationary",
        "walking",
        "vehicle",
        "mixed",
        "unknown"
    ]

    activity_context = data.get("activity_context")

    if (
        activity_context is not None
        and activity_context not in allowed_activities
    ):
        return jsonify({
            "success": False,
            "message": "Invalid activity_context"
        }), 400

    try:
        connection = get_db_connection()

        cursor = connection.execute("""
            INSERT INTO sensor_readings (
                device_id,
                timestamp,
                latitude,
                longitude,
                gps_accuracy,
                acceleration_x,
                acceleration_y,
                acceleration_z,
                acceleration_magnitude,
                peak_acceleration,
                gyroscope_alpha,
                gyroscope_beta,
                gyroscope_gamma,
                gyroscope_magnitude,
                acceleration_source,
                acceleration_unit,
                gyroscope_unit,
                sampling_interval_ms,
                holding_method,
                activity_context,
                source_type
            )
            VALUES (
                ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
                ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
            )
        """, (
            device_id.strip(),
            timestamp,
            latitude,
            longitude,
            numeric_values["gps_accuracy"],
            numeric_values["acceleration_x"],
            numeric_values["acceleration_y"],
            numeric_values["acceleration_z"],
            numeric_values["acceleration_magnitude"],
            numeric_values["peak_acceleration"],
            numeric_values["gyroscope_alpha"],
            numeric_values["gyroscope_beta"],
            numeric_values["gyroscope_gamma"],
            numeric_values["gyroscope_magnitude"],
            acceleration_source,
            data["acceleration_unit"],
            data["gyroscope_unit"],
            int(interval) if interval is not None else None,
            holding_method,
            activity_context,
            "real_android_sensor_test"
        ))

        reading_id = cursor.lastrowid
        connection.commit()
        connection.close()

        return jsonify({
            "success": True,
            "message": "Sensor reading stored successfully",
            "reading_id": reading_id
        }), 201

    except Exception:
        return jsonify({
            "success": False,
            "message": "Could not store sensor reading"
        }), 500


@api.route("/sensor-readings", methods=["GET"])
def get_sensor_readings():
    """Retrieve stored Android sensor readings."""

    connection = get_db_connection()

    try:
        rows = connection.execute("""
            SELECT *
            FROM sensor_readings
            ORDER BY reading_id DESC
            LIMIT 500
        """).fetchall()

        readings = [dict(row) for row in rows]

        return jsonify({
            "success": True,
            "count": len(readings),
            "data": readings
        }), 200

    finally:
        connection.close()

        # --------------------------------------------------
# ROAD PHOTO UPLOAD
# --------------------------------------------------


@api.route("/road-photos", methods=["POST"])
def upload_road_photo():
    """Receive a road photo only when capture-location evidence is available."""

    from flask import current_app
    from datetime import datetime, timezone
    from pathlib import Path

    photo = request.files.get("photo")

    if photo is None:
        return jsonify({
            "success": False,
            "message": "Please select a photo."
        }), 400

    def read_coordinate(field, minimum, maximum):
        raw_value = request.form.get(field)

        if raw_value is None or raw_value.strip() == "":
            return None

        try:
            value = float(raw_value)

            if not math.isfinite(value):
                raise ValueError

            if not minimum <= value <= maximum:
                raise ValueError

            return value

        except (ValueError, TypeError):
            raise ValueError(f"Invalid {field} value.")

    try:
        # Current phone location is stored separately for auditing.
        upload_latitude = read_coordinate("latitude", -90, 90)
        upload_longitude = read_coordinate("longitude", -180, 180)
        gps_accuracy = read_coordinate("gps_accuracy", 0, 100000)

        if (upload_latitude is None) != (upload_longitude is None):
            raise ValueError(
                "Both upload latitude and longitude must be provided together."
            )

        # Camera workflow coordinates are separate from upload coordinates.
        camera_latitude = read_coordinate(
            "camera_capture_latitude", -90, 90
        )
        camera_longitude = read_coordinate(
            "camera_capture_longitude", -180, 180
        )

        if (camera_latitude is None) != (camera_longitude is None):
            raise ValueError(
                "Both camera capture coordinates must be provided together."
            )

        capture_method = request.form.get(
            "capture_method", ""
        ).strip().lower()

        if capture_method not in ("camera", "gallery"):
            raise ValueError(
                "Please select a photo using the camera or gallery."
            )

    except ValueError as error:
        return jsonify({
            "success": False,
            "message": str(error)
        }), 400

    report_id = request.form.get("report_id")

    if report_id:
        try:
            report_id = int(report_id)

            if report_id <= 0:
                raise ValueError

        except (ValueError, TypeError):
            return jsonify({
                "success": False,
                "message": "Invalid report_id."
            }), 400

    storage_directory = (
        Path(current_app.root_path)
        / "uploads"
        / "road_photos"
    )

    saved_photo = None
    connection = None

    try:
        saved_photo = process_uploaded_photo(
            photo,
            storage_directory
        )

        exif_latitude = saved_photo["capture_latitude"]
        exif_longitude = saved_photo["capture_longitude"]
        captured_at = saved_photo["captured_at"]

        # Prefer actual coordinates embedded in the image.
        if exif_latitude is not None and exif_longitude is not None:
            capture_latitude = exif_latitude
            capture_longitude = exif_longitude
            location_source = "exif_capture"

        # Only the camera workflow may use separately recorded GPS.
        elif (
            capture_method == "camera"
            and camera_latitude is not None
            and camera_longitude is not None
        ):
            capture_latitude = camera_latitude
            capture_longitude = camera_longitude
            location_source = "device_capture"

            camera_recorded_at = request.form.get(
                "camera_capture_recorded_at", ""
            ).strip()

            if not camera_recorded_at:
                raise ValueError(
                    "Camera capture time is missing. Please take the photo again."
                )

            try:
                parsed_time = datetime.fromisoformat(
                    camera_recorded_at.replace("Z", "+00:00")
                )

                if parsed_time.tzinfo is None:
                    raise ValueError

                captured_at = parsed_time.isoformat()

            except (ValueError, TypeError):
                raise ValueError(
                    "Invalid camera capture time. Please take the photo again."
                )

        else:
            raise ValueError(
                "Photo rejected: capture GPS is missing. "
                "Gallery photos must contain EXIF GPS. "
                "Camera photos must have GPS recorded during the camera workflow."
            )

        # Map coordinates can ONLY come from capture coordinates.
        map_latitude = capture_latitude
        map_longitude = capture_longitude

        uploaded_at = datetime.now(timezone.utc).isoformat()

        connection = get_db_connection()

        if report_id is not None:
            report_exists = connection.execute(
                """
                SELECT report_id
                FROM road_reports
                WHERE report_id = ?
                """,
                (report_id,)
            ).fetchone()

            if report_exists is None:
                raise ValueError(
                    "The linked road report does not exist."
                )

        cursor = connection.execute(
            """
            INSERT INTO road_photos (
                stored_filename,
                original_filename,
                mime_type,
                file_size,
                sha256_hash,
                capture_latitude,
                capture_longitude,
                captured_at,
                upload_latitude,
                upload_longitude,
                upload_gps_accuracy,
                map_latitude,
                map_longitude,
                location_source,
                report_id,
                screening_status,
                road_content_status,
                ai_detection_status,
                screening_reason,
                uploaded_at
            )
            VALUES (
                ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
                ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
            )
            """,
            (
                saved_photo["stored_filename"],
                saved_photo["original_filename"],
                saved_photo["mime_type"],
                saved_photo["file_size"],
                saved_photo["sha256_hash"],
                capture_latitude,
                capture_longitude,
                captured_at,
                upload_latitude,
                upload_longitude,
                gps_accuracy,
                map_latitude,
                map_longitude,
                location_source,
                report_id,
                "pending",
                "not_run",
                "not_run",
                "Awaiting road-content and AI-image screening.",
                uploaded_at
            )
        )

        photo_id = cursor.lastrowid
        connection.commit()

        return jsonify({
            "success": True,
            "message": "Photo uploaded and queued for screening.",
            "photo_id": photo_id,
            "screening_status": "pending",
            "location_source": location_source,
            "map_location_available": True,
            "uploaded_at": uploaded_at
        }), 201

    except ValueError as error:
        if connection is not None:
            connection.rollback()

        if saved_photo is not None:
            stored_path = (
                storage_directory / saved_photo["stored_filename"]
            )

            if stored_path.exists():
                stored_path.unlink()

        return jsonify({
            "success": False,
            "message": str(error)
        }), 400

    except Exception:
        if connection is not None:
            connection.rollback()

        if saved_photo is not None:
            stored_path = (
                storage_directory / saved_photo["stored_filename"]
            )

            if stored_path.exists():
                stored_path.unlink()

        current_app.logger.exception(
            "Road photo upload failed."
        )

        return jsonify({
            "success": False,
            "message": "Could not upload the photo. Please try again."
        }), 500

    finally:
        if connection is not None:
            connection.close()



# --------------------------------------------------
# MUNICIPAL ROAD PHOTO MANAGEMENT
# --------------------------------------------------

@api.route("/road-photos", methods=["GET"])
def get_road_photos():
    """Return road photos for the authenticated municipal dashboard."""

    status = request.args.get("status", "all").strip().lower()

    allowed_statuses = {
        "all",
        "pending",
        "approved",
        "rejected"
    }

    if status not in allowed_statuses:
        return jsonify({
            "success": False,
            "message": "Invalid photo screening status."
        }), 400

    connection = get_db_connection()

    try:
        query = """
            SELECT
                p.photo_id,
                p.original_filename,
                p.mime_type,
                p.file_size,
                p.sha256_hash,
                p.capture_latitude,
                p.capture_longitude,
                p.captured_at,
                p.upload_latitude,
                p.upload_longitude,
                p.upload_gps_accuracy,
                p.map_latitude,
                p.map_longitude,
                p.location_source,
                p.report_id,
                p.screening_status,
                p.road_content_status,
                p.ai_detection_status,
                p.screening_reason,
                p.uploaded_at,
                p.reviewed_at,
                r.severity_level,
                r.severity_score,
                r.event_type
            FROM road_photos AS p
            LEFT JOIN road_reports AS r
                ON p.report_id = r.report_id
        """

        parameters = []

        if status != "all":
            query += " WHERE p.screening_status = ?"
            parameters.append(status)

        query += " ORDER BY p.uploaded_at DESC"

        rows = connection.execute(
            query,
            parameters
        ).fetchall()

        photos = []

        for row in rows:
            photo = dict(row)

            photo["image_url"] = (
                f"/api/road-photos/{photo['photo_id']}/image"
            )

            photos.append(photo)

        return jsonify({
            "success": True,
            "count": len(photos),
            "photos": photos
        }), 200

    except Exception:
        current_app.logger.exception(
            "Could not retrieve road photos."
        )

        return jsonify({
            "success": False,
            "message": "Could not load road photos."
        }), 500

    finally:
        connection.close()


@api.route("/road-photos/<int:photo_id>/image", methods=["GET"])
def get_road_photo_image(photo_id):
    """Serve a privately stored road photo to authenticated employees."""

    connection = get_db_connection()

    try:
        photo = connection.execute(
            """
            SELECT stored_filename, mime_type
            FROM road_photos
            WHERE photo_id = ?
            """,
            (photo_id,)
        ).fetchone()

        if photo is None:
            return jsonify({
                "success": False,
                "message": "Photo not found."
            }), 404

        storage_directory = (
            Path(current_app.root_path)
            / "uploads"
            / "road_photos"
        ).resolve()

        image_path = (
            storage_directory / photo["stored_filename"]
        ).resolve()

        # Prevent paths outside the private photo directory.
        if image_path.parent != storage_directory:
            return jsonify({
                "success": False,
                "message": "Invalid photo storage path."
            }), 400

        if not image_path.is_file():
            return jsonify({
                "success": False,
                "message": "Photo file is missing."
            }), 404

        response = send_file(
            image_path,
            mimetype=photo["mime_type"],
            conditional=True,
            max_age=0
        )

        response.headers["Cache-Control"] = "private, no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"

        return response

    except Exception:
        current_app.logger.exception(
            "Could not serve road photo."
        )

        return jsonify({
            "success": False,
            "message": "Could not display this photo."
        }), 500

    finally:
        connection.close()


@api.route("/road-photos/<int:photo_id>", methods=["DELETE"])
def delete_road_photo(photo_id):
    """Permanently delete a road photo for an authenticated employee."""

    connection = get_db_connection()
    image_path = None

    try:
        photo = connection.execute(
            """
            SELECT stored_filename
            FROM road_photos
            WHERE photo_id = ?
            """,
            (photo_id,)
        ).fetchone()

        if photo is None:
            return jsonify({
                "success": False,
                "message": "Photo not found."
            }), 404

        storage_directory = (
            Path(current_app.root_path)
            / "uploads"
            / "road_photos"
        ).resolve()

        image_path = (
            storage_directory / photo["stored_filename"]
        ).resolve()

        # Prevent deletion outside the private photo directory.
        if image_path.parent != storage_directory:
            return jsonify({
                "success": False,
                "message": "Invalid photo storage path."
            }), 400

        # Delete the database record first.
        connection.execute(
            "DELETE FROM road_photos WHERE photo_id = ?",
            (photo_id,)
        )
        connection.commit()

        # Then remove the physical image file.
        try:
            image_path.unlink(missing_ok=True)
        except OSError:
            current_app.logger.exception(
                "Photo record deleted, but image file cleanup failed."
            )

            return jsonify({
                "success": True,
                "message": (
                    "Photo record deleted, but its image file "
                    "could not be removed."
                )
            }), 200

        return jsonify({
            "success": True,
            "message": "Road photo deleted successfully.",
            "photo_id": photo_id
        }), 200

    except Exception:
        connection.rollback()

        current_app.logger.exception(
            "Could not delete road photo."
        )

        return jsonify({
            "success": False,
            "message": "Could not delete the road photo."
        }), 500

    finally:
        connection.close()
