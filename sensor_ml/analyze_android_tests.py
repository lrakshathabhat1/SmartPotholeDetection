
from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw"
OUTPUT_DIR = BASE_DIR / "data" / "processed"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

recordings = {
    "android_hand_mixed_test.csv": {
        "holding_method": "handheld",
        "activity_context": "mixed",
        "output": "android_hand_mixed_test_cleaned.csv"
    },
    "android_stationary_handheld_test.csv": {
        "holding_method": "handheld",
        "activity_context": "stationary",
        "output": "android_stationary_handheld_test_cleaned.csv"
    }
}

required = [
    "acceleration_magnitude",
    "peak_acceleration",
    "gyroscope_magnitude"
]

for filename, metadata in recordings.items():
    file_path = RAW_DIR / filename

    print("\n" + "=" * 55)
    print("ANALYSING:", filename)
    print("=" * 55)

    if not file_path.exists():
        print("ERROR: File not found:", file_path)
        continue

    df = pd.read_csv(file_path)

    for column in required:
        df[column] = pd.to_numeric(df[column], errors="coerce")

    original_rows = len(df)

    cleaned = df.dropna(subset=required).copy()

    # Correct metadata based on the actual recording conditions.
    cleaned["holding_method"] = metadata["holding_method"]
    cleaned["activity_context"] = metadata["activity_context"]

    gps_count = cleaned[["latitude", "longitude"]].notna().all(axis=1).sum()

    print("Original rows:", original_rows)
    print("Valid motion readings:", len(cleaned))
    print("Missing motion rows:", original_rows - len(cleaned))
    print("Valid GPS readings:", gps_count)

    timestamps = pd.to_datetime(df["timestamp"], errors="coerce", utc=True)

    if timestamps.notna().any():
        duration = (
            timestamps.max() - timestamps.min()
        ).total_seconds()
        print("Recording duration:", round(duration, 2), "seconds")

    print("\nSensor statistics:")

    for column in required:
        print(
            column,
            "| Mean:", round(cleaned[column].mean(), 3),
            "| Median:", round(cleaned[column].median(), 3),
            "| Maximum:", round(cleaned[column].max(), 3)
        )

    output_path = OUTPUT_DIR / metadata["output"]
    cleaned.to_csv(output_path, index=False)

    print("\nCorrected holding method:", metadata["holding_method"])
    print("Corrected activity:", metadata["activity_context"])
    print("Cleaned file saved:", output_path)

print("\nAndroid sensor analysis completed.")
