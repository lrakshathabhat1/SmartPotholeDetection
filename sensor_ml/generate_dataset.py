
import csv
import random
import math
from datetime import datetime, timedelta, timezone
from pathlib import Path

# Make the results reproducible
random.seed(42)

# Output CSV file
OUTPUT_FILE = Path("data/raw/sensor_dataset.csv")
OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

# Approximate coordinates for simulated road reports
BASE_LATITUDE = 13.9299
BASE_LONGITUDE = 75.5681

# Number of samples for each event
SAMPLES_PER_CLASS = 300

# Sensor patterns used only for demonstration
EVENT_PATTERNS = {
    "normal": {
        "acceleration": (9.8, 0.5),
        "peak": (10.5, 0.6),
        "gyroscope": (0.3, 0.15)
    },
    "speed_breaker": {
        "acceleration": (13.0, 1.2),
        "peak": (15.0, 1.5),
        "gyroscope": (0.8, 0.3)
    },
    "pothole": {
        "acceleration": (17.0, 2.0),
        "peak": (21.0, 2.5),
        "gyroscope": (1.5, 0.5)
    }
}

columns = [
    "device_id",
    "timestamp",
    "latitude",
    "longitude",
    "acceleration_magnitude",
    "peak_acceleration",
    "gyroscope_magnitude",
    "event_type",
    "source"
]

rows = []

start_time = datetime.now(timezone.utc)

for event_type, pattern in EVENT_PATTERNS.items():

    for i in range(SAMPLES_PER_CLASS):

        acceleration = max(
            0,
            random.gauss(*pattern["acceleration"])
        )

        peak_acceleration = max(
            acceleration,
            random.gauss(*pattern["peak"])
        )

        gyroscope = max(
            0,
            random.gauss(*pattern["gyroscope"])
        )

        latitude = BASE_LATITUDE + random.uniform(-0.01, 0.01)
        longitude = BASE_LONGITUDE + random.uniform(-0.01, 0.01)

        timestamp = (
            start_time + timedelta(seconds=len(rows))
        ).isoformat()

        rows.append({
            "device_id": "PHONE-SIM-001",
            "timestamp": timestamp,
            "latitude": round(latitude, 6),
            "longitude": round(longitude, 6),
            "acceleration_magnitude": round(acceleration, 3),
            "peak_acceleration": round(peak_acceleration, 3),
            "gyroscope_magnitude": round(gyroscope, 3),
            "event_type": event_type,
            "source": "simulation"
        })

# Shuffle records so classes are mixed
random.shuffle(rows)

# Write the dataset
with OUTPUT_FILE.open("w", newline="", encoding="utf-8") as file:
    writer = csv.DictWriter(file, fieldnames=columns)
    writer.writeheader()
    writer.writerows(rows)

print("Sensor dataset generated successfully!")
print(f"Total records: {len(rows)}")
print(f"Output file: {OUTPUT_FILE}")
print("Event distribution:")

for event_type in EVENT_PATTERNS:
    count = sum(row["event_type"] == event_type for row in rows)
    print(f"{event_type}: {count}")

print("Data source: simulation")
