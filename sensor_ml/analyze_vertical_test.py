
from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw"
PROCESSED_DIR = BASE_DIR / "data" / "processed"

PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

vertical_file = RAW_DIR / "android_vertical_stationary_test.csv"
previous_file = PROCESSED_DIR / "android_stationary_handheld_test_cleaned.csv"

columns = [
    "acceleration_magnitude",
    "peak_acceleration",
    "gyroscope_magnitude"
]

print("\n" + "=" * 60)
print("VERTICAL PHONE SENSOR ANALYSIS")
print("=" * 60)

if not vertical_file.exists():
    raise FileNotFoundError(vertical_file)

vertical = pd.read_csv(vertical_file)

for column in columns:
    vertical[column] = pd.to_numeric(
        vertical[column], errors="coerce"
    )

vertical_clean = vertical.dropna(subset=columns).copy()

vertical_clean["holding_method"] = "handheld"
vertical_clean["activity_context"] = "stationary"
vertical_clean["phone_orientation"] = "vertical_portrait"

print("\nVERTICAL RECORDING")
print("Original rows:", len(vertical))
print("Valid readings:", len(vertical_clean))
print("Missing motion rows:", len(vertical) - len(vertical_clean))

gps_count = vertical_clean[
    ["latitude", "longitude"]
].notna().all(axis=1).sum()

print("Valid GPS readings:", gps_count)

timestamps = pd.to_datetime(
    vertical_clean["timestamp"],
    errors="coerce",
    utc=True
)

if timestamps.notna().any():
    duration = (
        timestamps.max() - timestamps.min()
    ).total_seconds()
    print("Duration:", round(duration, 2), "seconds")

print("\nVERTICAL SENSOR STATISTICS")

for column in columns:
    print("\n", column)
    print("Mean:", round(vertical_clean[column].mean(), 3))
    print("Median:", round(vertical_clean[column].median(), 3))
    print("Maximum:", round(vertical_clean[column].max(), 3))
    print("Standard deviation:", round(vertical_clean[column].std(), 3))

clean_path = PROCESSED_DIR / "android_vertical_stationary_test_cleaned.csv"
vertical_clean.to_csv(clean_path, index=False)

print("\nCleaned vertical recording saved:", clean_path)

# Compare with the previous stationary handheld recording.
print("\n" + "=" * 60)
print("VERTICAL VS PREVIOUS STATIONARY HANDHELD")
print("=" * 60)

if not previous_file.exists():
    print("Previous stationary recording not found.")
else:
    previous = pd.read_csv(previous_file)

    for column in columns:
        previous[column] = pd.to_numeric(
            previous[column], errors="coerce"
        )

    previous = previous.dropna(subset=columns)

    for column in columns:
        old_mean = previous[column].mean()
        new_mean = vertical_clean[column].mean()

        if old_mean != 0:
            difference = ((new_mean - old_mean) / old_mean) * 100
            difference = round(difference, 2)
        else:
            difference = "Not calculable"

        print(
            f"\n{column}\n"
            f"Previous stationary mean: {old_mean:.3f}\n"
            f"Vertical stationary mean: {new_mean:.3f}\n"
            f"Percentage difference: {difference}%"
        )

print("\nIMPORTANT:")
print("Both recordings are handheld baseline tests.")
print("They are not road-condition or pothole samples.")
print("Gyroscope readings are in the browser's recorded units.")
print("\nVertical sensor analysis completed.")
