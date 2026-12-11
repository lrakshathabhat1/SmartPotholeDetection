
import joblib
import pandas as pd

from pathlib import Path

MODEL_PATH = Path("models/random_forest_model.joblib")

FEATURES = [
    "acceleration_magnitude",
    "peak_acceleration",
    "gyroscope_magnitude"
]


def predict_event(acceleration, peak_acceleration, gyroscope):

    if not MODEL_PATH.exists():
        raise FileNotFoundError(
            "Trained model not found. Run train_model.py first."
        )

    # Load the trained model
    model = joblib.load(MODEL_PATH)

    # Prepare sensor readings
    sensor_data = pd.DataFrame(
        [[acceleration, peak_acceleration, gyroscope]],
        columns=FEATURES
    )

    # Predict road condition
    prediction = model.predict(sensor_data)[0]

    # Get prediction probabilities
    probabilities = model.predict_proba(sensor_data)[0]

    # Get confidence for predicted class
    confidence = max(probabilities)

    print("\n========== ROAD EVENT PREDICTION ==========")

    print(f"Acceleration magnitude: {acceleration} m/s²")
    print(f"Peak acceleration: {peak_acceleration} m/s²")
    print(f"Gyroscope magnitude: {gyroscope} rad/s")

    print("\nPredicted event:", prediction)
    print(f"Confidence: {confidence:.2%}")

    print("\nClass probabilities:")

    for event, probability in zip(
        model.classes_,
        probabilities
    ):
        print(f"{event}: {probability:.2%}")


if __name__ == "__main__":

    # Example simulated sensor readings
    predict_event(
        acceleration=10.0,
        peak_acceleration=11.0,
        gyroscope=0.3
    )
