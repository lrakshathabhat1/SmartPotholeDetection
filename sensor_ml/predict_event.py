
import joblib
import pandas as pd

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
MODEL_PATH = BASE_DIR / "models" / "random_forest_model.joblib"

FEATURES = [
    "acceleration_magnitude",
    "peak_acceleration",
    "gyroscope_magnitude"
]


def predict_event(acceleration, peak_acceleration, gyroscope):
    """Predict a road event and return the prediction and confidence."""

    if not MODEL_PATH.exists():
        raise FileNotFoundError(
            "Trained model not found. Run sensor_ml/train_model.py first."
        )

    model = joblib.load(MODEL_PATH)

    sensor_data = pd.DataFrame(
        [[acceleration, peak_acceleration, gyroscope]],
        columns=FEATURES
    )

    prediction = str(model.predict(sensor_data)[0])

    probabilities = model.predict_proba(sensor_data)[0]

    confidence = float(max(probabilities))

    class_probabilities = {
        str(event): round(float(probability), 4)
        for event, probability in zip(model.classes_, probabilities)
    }

    result = {
        "event_type": prediction,
        "confidence": round(confidence, 4),
        "class_probabilities": class_probabilities
    }

    print("\n========== ROAD EVENT PREDICTION ==========")
    print(f"Acceleration magnitude: {acceleration} m/s²")
    print(f"Peak acceleration: {peak_acceleration} m/s²")
    print(f"Gyroscope magnitude: {gyroscope} rad/s")
    print(f"\nPredicted event: {prediction}")
    print(f"Confidence: {confidence:.2%}")

    return result


if __name__ == "__main__":
    prediction = predict_event(
        acceleration=10.0,
        peak_acceleration=11.0,
        gyroscope=0.3
    )

    print("\nReturned result:")
    print(prediction)
