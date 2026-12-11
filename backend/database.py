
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

        connection.commit()

    finally:
        connection.close()
