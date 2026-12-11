
import sys
from pathlib import Path
from datetime import datetime, timezone

import requests

# Make the project root available for imports.
BASE_DIR = Path(__file__).resolve().parent.parent

if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from sensor_ml.predict_event import predict_event

API_URL = "http://127.0.0.1:5000/api/reports"


def submit_report():
    # Simulated sensor readings for integration testing.
    device_id = "PHONE-SIM-001"

    latitude = 13.9299
    longitude = 75.5681

    acceleration = 17.0
    peak_acceleration = 21.0
    gyroscope = 1.5

    print("\nRunning road event prediction...")

    # Reuse Member 2's trained ML model.
    prediction = predict_event(
        acceleration=acceleration,
        peak_acceleration=peak_acceleration,
        gyroscope=gyroscope
    )

    report = {
        "device_id": device_id,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "latitude": latitude,
        "longitude": longitude,
        "acceleration_magnitude": acceleration,
        "peak_acceleration": peak_acceleration,
        "gyroscope_magnitude": gyroscope,
        "event_type": prediction["event_type"],
        "confidence": prediction["confidence"],
        "source": "simulation"
    }

    print("\nSubmitting report to Flask backend...")

    try:
        response = requests.post(
            API_URL,
            json=report,
            timeout=10
        )

        print("\nHTTP Status:", response.status_code)

        try:
            print("Backend response:")
            print(response.json())
        except ValueError:
            print(response.text)

        response.raise_for_status()

        print("\nReport submitted successfully!")

    except requests.exceptions.ConnectionError:
        print("\nCould not connect to the backend.")
        print("Make sure your Flask server is running.")

    except requests.exceptions.Timeout:
        print("\nThe backend request timed out.")

    except requests.exceptions.RequestException as error:
        print("\nReport submission failed:", error)


if __name__ == "__main__":
    submit_report()
