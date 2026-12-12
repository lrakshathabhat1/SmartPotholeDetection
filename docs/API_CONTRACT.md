# RoadWatch – API Contract

**Project:** Secure Crowdsourced Road Quality Monitoring and Pothole Severity Detection System  
**Application:** RoadWatch  
**Backend:** Flask + SQLite  
**API Base URL:** `http://127.0.0.1:5000/api`  
**Status:** Implemented local development API

---

## 1. Overview

The RoadWatch backend provides REST API endpoints for:

- Submitting and retrieving classified road reports.
- Storing raw Android sensor readings.
- Calculating pothole severity using the Pothole Damage Index (PDI).
- Geographically grouping pothole reports using DBSCAN.
- Generating analytics and CSV exports.
- Verifying report integrity using SHA-256 hashes and RSA digital signatures.

The system maintains two separate data flows:

1. **Classified road reports:** Sensor features are passed through the Random Forest prediction module and submitted to the report API.
2. **Raw Android sensor readings:** Individual readings are stored separately for monitoring and future model development. They are not automatically classified by the current model.

## 2. General API Conventions

| Property | Convention |
|---|---|
| Protocol | HTTP |
| Data format | JSON |
| Character encoding | UTF-8 |
| Database | SQLite |
| Latitude | Decimal degrees |
| Longitude | Decimal degrees |
| Acceleration | m/s² |
| Classified report gyroscope magnitude | rad/s |
| Raw Android gyroscope measurements | degrees/second |
| Confidence | Decimal between 0 and 1 |
| Timestamp | ISO 8601 string |
| Missing optional values | null |

The API runs locally during development at `http://127.0.0.1:5000`.

## 3. Road Report API

### 3.1 Submit a Road Report

**Endpoint:** `POST /api/reports`

Submits a classified road event to the backend.

Required JSON fields:

| Field | Type | Description |
|---|---|---|
| device_id | String | Device identifier |
| timestamp | String | ISO 8601 timestamp with timezone |
| latitude | Number | GPS latitude |
| longitude | Number | GPS longitude |
| event_type | String | normal, speed_breaker, or pothole |
| confidence | Number | Model confidence from 0 to 1 |
| source | String | live or simulation |

Optional sensor fields:

| Field | Type | Description |
|---|---|---|
| acceleration_magnitude | Number | Acceleration magnitude in m/s² |
| peak_acceleration | Number | Peak acceleration in m/s² |
| gyroscope_magnitude | Number | Gyroscope magnitude in rad/s |

Example request:

```json
{
  "device_id": "PHONE-SIM-001",
  "timestamp": "2026-12-12T10:30:00Z",
  "latitude": 13.9299,
  "longitude": 75.5681,
  "acceleration_magnitude": 17.0,
  "peak_acceleration": 21.0,
  "gyroscope_magnitude": 1.5,
  "event_type": "pothole",
  "confidence": 0.995,
  "source": "simulation"
}
```

The backend validates the input, calculates the integrity hash, generates a digital signature, and stores the report.

For pothole reports, PDI is calculated when all three sensor measurements are available.

**Successful response:** HTTP 201.

The response includes the submission status and report information, including the generated report ID, PDI result when available, and digital-signature status.

### 3.2 Retrieve Road Reports

**Endpoint:** `GET /api/reports`

Returns stored road reports.

Optional query filters:

- `event_type`
- `severity`
- `source`

Example:

```text
GET /api/reports?event_type=pothole
```

### 3.3 Retrieve a Specific Report

**Endpoint:** `GET /api/reports/{report_id}`

Returns the details of a report identified by its unique ID.

Example:

```text
GET /api/reports/7
```

### 3.4 Verify Report Integrity

**Endpoint:** `GET /api/reports/{report_id}/verify`

Checks the report's stored integrity hash and digital signature.

The verification result includes:

- `hash_valid`
- `signature_valid`
- `integrity_valid`
- `report_id`
- `verification_status`

A valid report should pass both hash and signature verification.

### 3.5 Integrity Summary

**Endpoint:** `GET /api/integrity/summary`

Returns aggregate integrity information, including:

- Total reports.
- Signed reports.
- Verified reports.
- Pending reports.
- Tampered reports.

This endpoint provides a summary of report verification status.

## 4. Raw Android Sensor Reading API

### 4.1 Submit a Sensor Reading

**Endpoint:** `POST /api/sensor-readings`

Stores one raw sensor reading from the Android browser-based sensor collection page.

Required fields:

| Field | Type | Description |
|---|---|---|
| device_id | String | Device identifier |
| timestamp | String | ISO 8601 timestamp |
| acceleration_unit | String | Must be `m/s^2` |
| gyroscope_unit | String | Must be `degrees/second` |

Optional fields:

| Field | Type | Description |
|---|---|---|
| latitude | Number | GPS latitude |
| longitude | Number | GPS longitude |
| gps_accuracy | Number | GPS accuracy |
| acceleration_x | Number | X-axis acceleration |
| acceleration_y | Number | Y-axis acceleration |
| acceleration_z | Number | Z-axis acceleration |
| acceleration_magnitude | Number | Acceleration magnitude |
| peak_acceleration | Number | Peak acceleration |
| gyroscope_alpha | Number | Gyroscope alpha value |
| gyroscope_beta | Number | Gyroscope beta value |
| gyroscope_gamma | Number | Gyroscope gamma value |
| gyroscope_magnitude | Number | Gyroscope magnitude |
| sampling_interval_ms | Number | Sampling interval |
| acceleration_source | String | Acceleration measurement source |
| holding_method | String | Phone holding position |
| activity_context | String | Activity context |

Example request:

```json
{
  "device_id": "ANDROID-DEVICE-001",
  "timestamp": "2026-12-12T10:30:00Z",
  "latitude": 13.92230,
  "longitude": 75.58854,
  "gps_accuracy": 10.0,
  "acceleration_x": 0.2,
  "acceleration_y": 0.1,
  "acceleration_z": 0.3,
  "acceleration_magnitude": 0.37,
  "peak_acceleration": 0.5,
  "gyroscope_alpha": 0.1,
  "gyroscope_beta": 0.2,
  "gyroscope_gamma": 0.1,
  "gyroscope_magnitude": 0.25,
  "acceleration_source": "acceleration_excluding_gravity",
  "acceleration_unit": "m/s^2",
  "gyroscope_unit": "degrees/second",
  "sampling_interval_ms": 100,
  "holding_method": "handheld",
  "activity_context": "stationary"
}
```

The backend validates and stores each reading separately.

**Successful response:** HTTP 201.

### 4.2 Retrieve Sensor Readings

**Endpoint:** `GET /api/sensor-readings`

Returns stored raw Android sensor readings.

The dashboard uses this endpoint to display sensor statistics and recent readings.

**Important:** Raw Android readings are not automatically sent to the Random Forest classifier or used to calculate PDI. The current ML model uses a different feature distribution and gyroscope unit convention.

## 5. Analytics API

### 5.1 Analytics Summary

**Endpoint:** `GET /api/analytics/summary`

Returns overall road monitoring statistics used by the dashboard.

### 5.2 Severity Analytics

**Endpoint:** `GET /api/analytics/severity`

Returns the distribution of road reports by severity category.

## 6. DBSCAN Clustering API

**Endpoint:** `GET /api/clusters`

Groups geographically nearby pothole reports using the DBSCAN clustering algorithm and the Haversine distance metric.

Current parameters:

| Parameter | Value |
|---|---|
| Distance threshold (`eps`) | 50 metres |
| Minimum samples (`min_samples`) | 2 |
| Distance metric | Haversine |
| Earth radius used | 6,371,000 metres |

The response provides cluster information, report counts, geographic centres, grouped report IDs, and unclustered noise reports.

Reports within the same geographic cluster represent nearby submissions. A cluster does not necessarily prove that every report describes a different physical pothole.

## 7. CSV Export API

**Endpoint:** `GET /api/reports/export`

Exports road report records in CSV format for further analysis and reporting.

## 8. Pothole Damage Index (PDI)

PDI is a heuristic severity score between 0 and 100.

Current sensor feature weights:

| Sensor feature | Weight |
|---|---:|
| Peak acceleration | 50% |
| Acceleration magnitude | 30% |
| Gyroscope magnitude | 20% |

Current severity categories:

| PDI score | Severity |
|---|---|
| 0–30 | Low |
| 31–60 | Medium |
| 61–100 | High |

PDI is calculated for pothole reports when all three required sensor measurements are available.

**Note:** The current PDI formula and thresholds are project-specific heuristics. They are not an officially established road damage measurement standard.

## 9. Database Structure

The application uses SQLite and currently maintains two primary tables.

### 9.1 `road_reports`

Stores classified road reports.

Important columns:

- `report_id`
- `device_id`
- `timestamp`
- `latitude`
- `longitude`
- `acceleration_magnitude`
- `peak_acceleration`
- `gyroscope_magnitude`
- `event_type`
- `confidence`
- `source`
- `severity_score`
- `severity_level`
- `verification_status`
- `integrity_hash`
- `digital_signature`
- `created_at`

### 9.2 `sensor_readings`

Stores raw Android sensor readings.

Important columns:

- `reading_id`
- `device_id`
- `timestamp`
- `latitude`
- `longitude`
- `gps_accuracy`
- Acceleration axis values and magnitude
- Peak acceleration
- Gyroscope axis values and magnitude
- Sensor units and measurement source
- Sampling interval
- Holding method
- Activity context
- `source_type`
- `created_at`

## 10. Security and Validation

The backend implements the following security-related features:

1. **Input validation:** Checks required fields, numeric values, coordinates, timestamps, event types, source values, and supported sensor units.
2. **SHA-256:** Generates an integrity hash for submitted classified road report data.
3. **RSA digital signatures:** Signs report data and verifies signatures.
4. **Tamper detection:** Compares stored report integrity information during verification.
5. **Environment configuration:** Uses environment variables for configuration and secret management.
6. **Fernet utilities:** Provides encryption and decryption functions for sensitive data.

**Security limitation:** Fernet encryption utilities are available, but the current SQLite report and sensor-reading tables are not encrypted at rest using Fernet.

## 11. Error Handling

The API returns HTTP error status codes when a request is invalid or cannot be processed.

Common cases include:

| HTTP status | Meaning |
|---|---|
| 200 | Successful retrieval or verification |
| 201 | Resource successfully created |
| 400 | Invalid JSON or input validation failure |
| 404 | Requested resource not found |
| 500 | Internal server error |

Error responses may contain a message, error code, or list of invalid fields depending on the endpoint.

## 12. Current Implementation Limitations

- The Random Forest training dataset contains simulated sensor data.
- The reported model accuracy of 98.33% applies to a held-out test split of that simulated dataset, not real-world road conditions.
- Raw Android sensor readings are collected and stored separately; they are not automatically classified.
- Android browser gyroscope readings use degrees/second, whereas the classified report and PDI pipeline expects rad/s.
- PDI is a heuristic score and requires validation using real road-condition data.
- DBSCAN groups reports by geographic proximity and cannot independently establish the physical identity of a pothole.
- The application is currently intended for local development and demonstration, not unrestricted production deployment.

## 13. Future API Improvements

- Add batch sensor-reading submission.
- Integrate calibrated real-world sensor data with the ML pipeline.
- Introduce authentication and role-based access control.
- Add pagination and additional report filters.
- Improve location-based duplicate report detection.
- Validate and refine PDI using labelled road-condition datasets.
- Add automated API tests and production-grade deployment configuration.

---

**Document maintenance:** Update this contract whenever an endpoint, request field, response structure, validation rule, or database schema changes. Verify actual implementation before documenting new functionality.