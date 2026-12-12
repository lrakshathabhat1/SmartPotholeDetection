
from pathlib import Path
import pandas as pd

# Project paths
BASE_DIR = Path(__file__).resolve().parent.parent
INPUT_FILE = BASE_DIR / "data" / "raw" / "android_hand_mixed.csv"
OUTPUT_FILE = BASE_DIR / "data" / "raw" / "android_hand_mixed_cleaned.csv"

# Load the tab-separated Android sensor CSV
df = pd.read_csv(INPUT_FILE, sep="\t")

print("Original dataset shape:", df.shape)

# Remove empty columns created during CSV export
df = df.loc[:, ~df.columns.astype(str).str.startswith("Unnamed")]

# Required sensor measurements
sensor_columns = [
    "acceleration_x",
    "acceleration_y",
    "acceleration_z",
    "acceleration_magnitude",
    "peak_acceleration",
    "gyroscope_alpha",
    "gyroscope_beta",
    "gyroscope_gamma",
    "gyroscope_magnitude"
]

# Convert timestamps
df["timestamp"] = pd.to_datetime(
    df["timestamp"],
    errors="coerce",
    utc=True
)

# Convert sensor and GPS fields to numeric values
numeric_columns = sensor_columns + [
    "latitude",
    "longitude",
    "gps_accuracy"
]

for column in numeric_columns:
    df[column] = pd.to_numeric(df[column], errors="coerce")

# Remove rows without a valid timestamp or complete sensor readings
df = df.dropna(subset=["timestamp"] + sensor_columns)

# Sort readings chronologically
df = df.sort_values("timestamp")

# Remove duplicate timestamps
df = df.drop_duplicates(subset=["timestamp"], keep="first")

# Keep unusual sensor values for investigation.
# Do not automatically delete high readings as they may be real movement.
df["holding_method"] = "hand"
df["activity_context"] = "mixed"
df["event_label"] = "unknown"
df["source_type"] = "real_android_sensor_test"

# Mark whether GPS is available for each reading
df["gps_valid"] = df[
    ["latitude", "longitude", "gps_accuracy"]
].notna().all(axis=1)

# Save cleaned dataset
df.to_csv(OUTPUT_FILE, index=False)

print("\n========== PREPROCESSING SUMMARY ==========")
print("Cleaned dataset shape:", df.shape)
print("Valid timestamps:", df["timestamp"].notna().sum())
print("GPS available:", df["gps_valid"].sum())
print("GPS missing:", (~df["gps_valid"]).sum())

print("\nSensor statistics:")
print(
    df[
        [
            "acceleration_magnitude",
            "peak_acceleration",
            "gyroscope_magnitude"
        ]
    ].describe()
)

print("\nCleaned file saved at:")
print(OUTPUT_FILE)
