
import pandas as pd
import joblib

from pathlib import Path
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix
)

# File paths
DATASET_PATH = Path("data/raw/sensor_dataset.csv")
MODEL_PATH = Path("models/random_forest_model.joblib")

# Features used for machine learning
FEATURES = [
    "acceleration_magnitude",
    "peak_acceleration",
    "gyroscope_magnitude"
]

# Target to predict
TARGET = "event_type"


def train_model():

    print("\n========== RANDOM FOREST MODEL TRAINING ==========")

    # Load dataset
    if not DATASET_PATH.exists():
        raise FileNotFoundError(
            f"Dataset not found: {DATASET_PATH}"
        )

    df = pd.read_csv(DATASET_PATH)

    # Validate required columns
    required_columns = FEATURES + [TARGET]

    missing_columns = [
        column for column in required_columns
        if column not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing dataset columns: {missing_columns}"
        )

    # Prepare input and output
    X = df[FEATURES]
    y = df[TARGET]

    print("\nTotal records:", len(df))
    print("Input features:", FEATURES)
    print("Classes:", sorted(y.unique()))

    # Split dataset into training and testing
    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=0.20,
        random_state=42,
        stratify=y
    )

    print("\nTraining records:", len(X_train))
    print("Testing records:", len(X_test))

    # Create Random Forest model
    model = RandomForestClassifier(
        n_estimators=200,
        random_state=42,
        class_weight="balanced"
    )

    # Train the model
    print("\nTraining model...")
    model.fit(X_train, y_train)

    print("Training completed!")

    # Make predictions
    predictions = model.predict(X_test)

    # Calculate accuracy
    accuracy = accuracy_score(y_test, predictions)

    print("\n========== MODEL EVALUATION ==========")

    print(f"\nAccuracy: {accuracy * 100:.2f}%")

    print("\nClassification Report:")
    print(
        classification_report(
            y_test,
            predictions,
            zero_division=0
        )
    )

    print("\nConfusion Matrix:")
    print(confusion_matrix(y_test, predictions))

    # Display feature importance
    print("\nFeature Importance:")

    for feature, importance in zip(
        FEATURES,
        model.feature_importances_
    ):
        print(f"{feature}: {importance:.4f}")

    # Save trained model
    MODEL_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    joblib.dump(model, MODEL_PATH)

    print("\n========== MODEL SAVED ==========")
    print(f"Model location: {MODEL_PATH}")
    print("Random Forest training completed successfully!")


if __name__ == "__main__":
    train_model()
