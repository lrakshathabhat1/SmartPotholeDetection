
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
    """Create the reports table and safely update its schema."""
    connection = get_db_connection()

    try:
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

        # Safely add digital_signature to existing databases
        columns = connection.execute(
            "PRAGMA table_info(road_reports)"
        ).fetchall()

        column_names = [column["name"] for column in columns]

        if "digital_signature" not in column_names:
            connection.execute("""
                ALTER TABLE road_reports
                ADD COLUMN digital_signature TEXT
            """)

        connection.commit()

    finally:
        connection.close()
