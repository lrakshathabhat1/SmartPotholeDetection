
from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data" / "processed"
OUTPUT_DIR = BASE_DIR / "reports" / "sensor_graphs"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

recordings = {
    "Mixed Handheld": "android_hand_mixed_test_cleaned.csv",
    "Stationary Handheld": "android_stationary_handheld_test_cleaned.csv"
}

columns = [
    ("acceleration_magnitude", "Acceleration Magnitude (m/s²)"),
    ("peak_acceleration", "Peak Acceleration (m/s²)"),
    ("gyroscope_magnitude", "Gyroscope Magnitude (degrees/second)")
]

for recording_name, filename in recordings.items():

    file_path = DATA_DIR / filename

    if not file_path.exists():
        print("File not found:", file_path)
        continue

    df = pd.read_csv(file_path)

    df["timestamp"] = pd.to_datetime(
        df["timestamp"], errors="coerce", utc=True
    )

    df = df.dropna(subset=["timestamp"]).copy()

    df = df.sort_values("timestamp")

    elapsed = (
        df["timestamp"] - df["timestamp"].iloc[0]
    ).dt.total_seconds()

    fig, axes = plt.subplots(3, 1, figsize=(12, 10))

    fig.suptitle(
        f"Android Sensor Analysis - {recording_name}",
        fontsize=15
    )

    for ax, (column, label) in zip(axes, columns):

        ax.plot(elapsed, df[column], marker=".", markersize=3)

        ax.set_title(label)
        ax.set_xlabel("Time (seconds)")
        ax.set_ylabel(label)
        ax.grid(True)

    plt.tight_layout()

    safe_name = recording_name.lower().replace(" ", "_")

    output_file = OUTPUT_DIR / f"{safe_name}.png"

    plt.savefig(output_file, dpi=150)
    plt.show()
    plt.close()

    print("Graph saved:", output_file)

print("\nAll sensor graphs generated successfully.")
