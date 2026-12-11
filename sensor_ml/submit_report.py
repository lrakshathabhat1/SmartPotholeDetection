
import joblib
import requests
import pandas as pd

from datetime import datetime, timezone
from pathlib import Path

MODEL_PATH = Path("models/random_forest_model.joblib")

API_URL = "http://127.0.0.1:5000/api/reports"

FEATURES = [
    "acceleration_magnitude",
    "peak_acceleration",
    "gyroscope_magnitude"
]


def create_report():

    if not MODEL_PATH.exists():
        raise FileNotFoundError(
            "Model not found. Run train_model.py first."
        )

    # Example simulated sensor readings
    sensor = {
        "device_id": "PHONE-SIM-001",
        "latitude": 13.9299,
        "longitude": 75.5681,
        "acceleration_magnitude": 17.0,
        "peak_acceleration": 21.0,
        "gyroscope_magnitude": 1.5
    }

    # Load trained model
    model = joblib.load(MODEL_PATH)

    # Prepare input
    input_data = pd.DataFrame(
        [[
            sensor["acceleration_magnitude"],
            sensor["peak_acceleration"],
            sensor["gyroscope_magnitude"]
        ]],
        columns=FEATURES
    )

    # Predict event
    event_type = model.predict(input_data)[0]

    probabilities = model.predict_proba(input_data)[0]
    confidence = float(max(probabilities))

    # Create API request using common contract
    report = {
        "device_id": sensor["device_id"],
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "latitude": sensor["latitude"],
        "longitude": sensor["longitude"],
        "acceleration_magnitude":
            sensor["acceleration_magnitude"],
        "peak_acceleration":
            sensor["peak_acceleration"],
        "gyroscope_magnitude":
            sensor["gyroscope_magnitude"],
        "event_type": event_type,
        "confidence": round(confidence, 4),
        "source": "simulation"
    }

    print("\nGenerated road event report:")
    print(pd.Series(report).to_string())

    print("\nSending report to backend...")

    try:
        response = requests.post(
            API_URL,
            json=report,
            timeout=10
        )

        print("\nBackend status:", response.status_code)
        print("Backend response:", response.text)

    except requests.exceptions.ConnectionError:
        print("\nBackend is not running or API is not available.")

    except requests.exceptions.RequestException as error:
        print("\nRequest failed:", error)


if __name__ == "__main__":
    create_report()
