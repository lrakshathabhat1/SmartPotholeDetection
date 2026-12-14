
import sqlite3
from config import Config


def get_db_connection():
    """Create and return a database connection."""
    Config.DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(Config.DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")

    return connection


def initialize_database():
    """Create and safely update RoadWatch database tables."""
    connection = get_db_connection()

    try:
        # Existing classified road reports table.
        connection.execute("""
            CREATE TABLE IF NOT EXISTS road_reports (
                report_id INTEGER PRIMARY KEY AUTOINCREMENT,
                device_id TEXT NOT NULL,
                timestamp TEXT NOT NULL,
                latitude REAL NOT NULL,
                longitude REAL NOT NULL,
                acceleration_magnitude REAL,
                peak_acceleration REAL,
                gyroscope_magnitude REAL,
                event_type TEXT NOT NULL
                    CHECK (event_type IN (
                        'normal',
                        'speed_breaker',
                        'pothole'
                    )),
                confidence REAL NOT NULL
                    CHECK (confidence >= 0 AND confidence <= 1),
                source TEXT NOT NULL
                    CHECK (source IN ('live', 'simulation')),
                severity_score REAL,
                severity_level TEXT
                    CHECK (
                        severity_level IS NULL OR
                        severity_level IN ('low', 'medium', 'high')
                    ),
                verification_status TEXT NOT NULL DEFAULT 'pending',
                integrity_hash TEXT,
                digital_signature TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Safely add digital_signature to older databases.
        report_columns = connection.execute(
            "PRAGMA table_info(road_reports)"
        ).fetchall()

        report_column_names = [
            column["name"] for column in report_columns
        ]

        if "digital_signature" not in report_column_names:
            connection.execute("""
                ALTER TABLE road_reports
                ADD COLUMN digital_signature TEXT
            """)

        # New table for raw Android sensor readings.
        connection.execute("""
            CREATE TABLE IF NOT EXISTS sensor_readings (
                reading_id INTEGER PRIMARY KEY AUTOINCREMENT,
                device_id TEXT NOT NULL,
                timestamp TEXT NOT NULL,

                latitude REAL,
                longitude REAL,
                gps_accuracy REAL,

                acceleration_x REAL,
                acceleration_y REAL,
                acceleration_z REAL,
                acceleration_magnitude REAL,
                peak_acceleration REAL,

                gyroscope_alpha REAL,
                gyroscope_beta REAL,
                gyroscope_gamma REAL,
                gyroscope_magnitude REAL,

                acceleration_source TEXT,
                acceleration_unit TEXT NOT NULL,
                gyroscope_unit TEXT NOT NULL,

                sampling_interval_ms INTEGER,
                holding_method TEXT,
                activity_context TEXT,

                source_type TEXT NOT NULL DEFAULT 'real_android_sensor_test',
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,

                CHECK (
                    latitude IS NULL OR
                    latitude BETWEEN -90 AND 90
                ),
                CHECK (
                    longitude IS NULL OR
                    longitude BETWEEN -180 AND 180
                ),
                CHECK (
                    gps_accuracy IS NULL OR gps_accuracy >= 0
                ),
                CHECK (
                    acceleration_magnitude IS NULL OR
                    acceleration_magnitude >= 0
                ),
                CHECK (
                    peak_acceleration IS NULL OR
                    peak_acceleration >= 0
                ),
                CHECK (
                    gyroscope_magnitude IS NULL OR
                    gyroscope_magnitude >= 0
                )
            )
        """)


        # Municipal employee accounts for secure dashboard access.
        connection.execute("""
            CREATE TABLE IF NOT EXISTS municipal_employees (
                employee_id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT NOT NULL UNIQUE COLLATE NOCASE,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL DEFAULT 'employee'
                    CHECK (role IN ('admin', 'employee')),
                is_active INTEGER NOT NULL DEFAULT 1,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Password reset tokens are stored as hashes, never as plain tokens.
        connection.execute("""
            CREATE TABLE IF NOT EXISTS password_reset_tokens (
                token_id INTEGER PRIMARY KEY AUTOINCREMENT,
                employee_id INTEGER NOT NULL,
                token_hash TEXT NOT NULL UNIQUE,
                expires_at TEXT NOT NULL,
                used_at TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (employee_id)
                    REFERENCES municipal_employees(employee_id)
                    ON DELETE CASCADE
            )
        """)


        # Geotagged road photos submitted from mobile devices.
        connection.execute("""
            CREATE TABLE IF NOT EXISTS road_photos (
                photo_id INTEGER PRIMARY KEY AUTOINCREMENT,

                stored_filename TEXT NOT NULL UNIQUE,
                original_filename TEXT NOT NULL,
                mime_type TEXT NOT NULL,
                file_size INTEGER NOT NULL,
                sha256_hash TEXT NOT NULL,

                capture_latitude REAL,
                capture_longitude REAL,
                captured_at TEXT,

                upload_latitude REAL,
                upload_longitude REAL,
                upload_gps_accuracy REAL,

                map_latitude REAL,
                map_longitude REAL,

                location_source TEXT NOT NULL DEFAULT 'unknown'
                    CHECK (location_source IN (
                        'exif_capture',
                        'device_capture',
                        'device_upload',
                        'unknown'
                    )),

                report_id INTEGER,

                screening_status TEXT NOT NULL DEFAULT 'pending'
                    CHECK (screening_status IN (
                        'pending',
                        'approved',
                        'rejected'
                    )),

                road_content_status TEXT NOT NULL DEFAULT 'not_run'
                    CHECK (road_content_status IN (
                        'not_run',
                        'road',
                        'unrelated',
                        'inconclusive'
                    )),

                ai_detection_status TEXT NOT NULL DEFAULT 'not_run'
                    CHECK (ai_detection_status IN (
                        'not_run',
                        'not_detected',
                        'suspected_ai',
                        'inconclusive'
                    )),

                screening_reason TEXT,

                reviewed_by INTEGER,
                reviewed_at TEXT,

                uploaded_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,

                CHECK (
                    capture_latitude IS NULL OR
                    capture_latitude BETWEEN -90 AND 90
                ),

                CHECK (
                    capture_longitude IS NULL OR
                    capture_longitude BETWEEN -180 AND 180
                ),

                CHECK (
                    upload_latitude IS NULL OR
                    upload_latitude BETWEEN -90 AND 90
                ),

                CHECK (
                    upload_longitude IS NULL OR
                    upload_longitude BETWEEN -180 AND 180
                ),

                CHECK (
                    map_latitude IS NULL OR
                    map_latitude BETWEEN -90 AND 90
                ),

                CHECK (
                    map_longitude IS NULL OR
                    map_longitude BETWEEN -180 AND 180
                ),

                CHECK (file_size > 0),

                FOREIGN KEY (report_id)
                    REFERENCES road_reports(report_id)
                    ON DELETE SET NULL,

                FOREIGN KEY (reviewed_by)
                    REFERENCES municipal_employees(employee_id)
                    ON DELETE SET NULL
            )
        """)

        # Indexes for dashboard filtering and map loading.
        connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_road_photos_status
            ON road_photos(screening_status)
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_road_photos_location
            ON road_photos(map_latitude, map_longitude)
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_road_photos_uploaded
            ON road_photos(uploaded_at)
        """)


        connection.commit()

    finally:
        connection.close()
