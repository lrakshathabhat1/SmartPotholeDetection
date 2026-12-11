
from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent

INPUT_FILE = (
    BASE_DIR / "data" / "raw" /
    "android_hand_mixed_cleaned.csv"
)

OUTPUT_FILE = (
    BASE_DIR / "data" / "raw" /
    "android_hand_mixed_windows.csv"
)

WINDOW_SECONDS = 5

# Load cleaned sensor data
df = pd.read_csv(INPUT_FILE)

df["timestamp"] = pd.to_datetime(
    df["timestamp"],
    errors="coerce",
    utc=True
)

df = df.dropna(subset=["timestamp"])
df = df.sort_values("timestamp").reset_index(drop=True)

# Assign each reading to a 5-second window
first_time = df["timestamp"].iloc[0]

elapsed_seconds = (
    df["timestamp"] - first_time
).dt.total_seconds()

df["window_id"] = (
    elapsed_seconds // WINDOW_SECONDS
).astype(int)

# Summarize each window
results = []

for window_id, group in df.groupby("window_id"):

    result = {
        "window_id": int(window_id),

        "window_start": group["timestamp"].min(),
        "window_end": group["timestamp"].max(),

        "sample_count": len(group),

        "acceleration_mean":
            group["acceleration_magnitude"].mean(),

        "acceleration_std":
            group["acceleration_magnitude"].std(),

        "acceleration_max":
            group["acceleration_magnitude"].max(),

        "peak_acceleration_max":
            group["peak_acceleration"].max(),

        "gyroscope_median":
            group["gyroscope_magnitude"].median(),

        "gyroscope_p95":
            group["gyroscope_magnitude"].quantile(0.95),

        "gyroscope_max":
            group["gyroscope_magnitude"].max(),

        "latitude":
            group["latitude"].median(),

        "longitude":
            group["longitude"].median(),

        "gps_accuracy":
            group["gps_accuracy"].median(),

        "event_label": "unknown",
        "holding_method": "hand",
        "activity_context": "mixed"
    }

    results.append(result)

window_df = pd.DataFrame(results)

window_df.to_csv(OUTPUT_FILE, index=False)

print("\n========== WINDOW SEGMENTATION ==========")

print("Original cleaned readings:", len(df))
print("Total windows:", len(window_df))

print("\nSamples per window:")
print(window_df["sample_count"].describe())

print("\nFirst five windows:")
print(window_df.head().to_string(index=False))

print("\nOutput saved to:")
print(OUTPUT_FILE)
