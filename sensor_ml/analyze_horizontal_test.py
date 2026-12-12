
from pathlib import Path
import pandas as pd

# Project paths
BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw"
PROCESSED_DIR = BASE_DIR / "data" / "processed"
PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

# Input files
horizontal_file = RAW_DIR / "android_horizontal_stationary_test.csv"
vertical_file = RAW_DIR / "android_vertical_stationary_test.csv"
handheld_file = RAW_DIR / "android_stationary_handheld_test.csv"

# Load CSV
df = pd.read_csv(horizontal_file)

# Convert sensor columns to numeric
sensor_columns = [
    "acceleration_magnitude",
    "peak_acceleration",
    "gyroscope_magnitude"
]

for column in sensor_columns:
    df[column] = pd.to_numeric(df[column], errors="coerce")

# Parse timestamps
df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce", utc=True)

# Keep rows with valid sensor readings
cleaned = df.dropna(subset=sensor_columns + ["timestamp"]).copy()

# Save cleaned data
cleaned_file = PROCESSED_DIR / "android_horizontal_stationary_test_cleaned.csv"
cleaned.to_csv(cleaned_file, index=False)

# Calculate recording statistics
def analyse_file(file_path, label):
    data = pd.read_csv(file_path)

    for column in sensor_columns:
        data[column] = pd.to_numeric(data[column], errors="coerce")

    data["timestamp"] = pd.to_datetime(
        data["timestamp"], errors="coerce", utc=True
    )

    valid = data.dropna(subset=sensor_columns + ["timestamp"])

    duration = (
        valid["timestamp"].max() - valid["timestamp"].min()
    ).total_seconds() if len(valid) > 1 else 0

    gps_count = (
        data[["latitude", "longitude"]]
        .apply(pd.to_numeric, errors="coerce")
        .dropna()
        .shape[0]
    )

    result = {
        "test": label,
        "original_rows": len(data),
        "valid_readings": len(valid),
        "gps_readings": gps_count,
        "duration_seconds": round(duration, 2)
    }

    for column in sensor_columns:
        result[column + "_mean"] = round(valid[column].mean(), 3)
        result[column + "_median"] = round(valid[column].median(), 3)
        result[column + "_max"] = round(valid[column].max(), 3)
        result[column + "_std"] = round(valid[column].std(), 3)

    return result


# Analyse all three recordings
results = [
    analyse_file(handheld_file, "Stationary handheld"),
    analyse_file(vertical_file, "Stationary vertical"),
    analyse_file(horizontal_file, "Stationary horizontal")
]

comparison = pd.DataFrame(results)

# Save comparison
comparison_file = BASE_DIR / "reports" / "stationary_orientation_comparison.csv"
comparison_file.parent.mkdir(parents=True, exist_ok=True)
comparison.to_csv(comparison_file, index=False)

# Display results
print("\n========== HORIZONTAL STATIONARY TEST ==========")
print(f"Original rows: {len(df)}")
print(f"Valid sensor readings: {len(cleaned)}")
print(f"Missing sensor readings: {len(df) - len(cleaned)}")

gps_count = (
    df[["latitude", "longitude"]]
    .apply(pd.to_numeric, errors="coerce")
    .dropna()
    .shape[0]
)
print(f"Valid GPS readings: {gps_count}")

if len(cleaned) > 1:
    duration = (
        cleaned["timestamp"].max() - cleaned["timestamp"].min()
    ).total_seconds()
    print(f"Recording duration: {duration:.2f} seconds")

print("\nSensor statistics:")
for column in sensor_columns:
    print(f"\n{column}")
    print(f"  Mean:   {cleaned[column].mean():.3f}")
    print(f"  Median: {cleaned[column].median():.3f}")
    print(f"  Maximum:{cleaned[column].max():.3f}")
    print(f"  Std:    {cleaned[column].std():.3f}")

print("\n========== THREE-TEST COMPARISON ==========")
print(
    comparison[
        [
            "test",
            "valid_readings",
            "duration_seconds",
            "acceleration_magnitude_mean",
            "peak_acceleration_mean",
            "gyroscope_magnitude_mean"
        ]
    ].to_string(index=False)
)

print("\nFiles saved:")
print(cleaned_file)
print(comparison_file)
print("\nAnalysis completed successfully!")
