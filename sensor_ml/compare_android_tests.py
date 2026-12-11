
from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data" / "processed"
REPORT_DIR = BASE_DIR / "reports"

REPORT_DIR.mkdir(parents=True, exist_ok=True)

recordings = {
    "Mixed Handheld": DATA_DIR / "android_hand_mixed_test_cleaned.csv",
    "Stationary Handheld": DATA_DIR / "android_stationary_handheld_test_cleaned.csv"
}

sensor_columns = [
    "acceleration_magnitude",
    "peak_acceleration",
    "gyroscope_magnitude"
]

results = {}

print("\n" + "=" * 65)
print("ANDROID SENSOR RECORDING COMPARISON")
print("=" * 65)

for recording_name, file_path in recordings.items():

    print("\nRecording:", recording_name)

    if not file_path.exists():
        print("ERROR: File not found:", file_path)
        continue

    df = pd.read_csv(file_path)

    for column in sensor_columns:
        df[column] = pd.to_numeric(df[column], errors="coerce")

    df = df.dropna(subset=sensor_columns)

    stats = {}

    stats["valid_readings"] = len(df)

    stats["valid_gps_readings"] = (
        df[["latitude", "longitude"]]
        .notna()
        .all(axis=1)
        .sum()
    )

    timestamps = pd.to_datetime(
        df["timestamp"],
        errors="coerce",
        utc=True
    )

    if timestamps.notna().any():
        duration = (
            timestamps.max() - timestamps.min()
        ).total_seconds()
    else:
        duration = 0

    stats["duration_seconds"] = round(duration, 2)

    for column in sensor_columns:
        stats[column + "_mean"] = round(df[column].mean(), 3)
        stats[column + "_median"] = round(df[column].median(), 3)
        stats[column + "_maximum"] = round(df[column].max(), 3)
        stats[column + "_std"] = round(df[column].std(), 3)

    results[recording_name] = stats

    print("Valid readings:", stats["valid_readings"])
    print("Valid GPS readings:", stats["valid_gps_readings"])
    print("Duration:", stats["duration_seconds"], "seconds")

    for column in sensor_columns:
        print("\n", column)
        print("Mean:", stats[column + "_mean"])
        print("Median:", stats[column + "_median"])
        print("Maximum:", stats[column + "_maximum"])
        print("Standard deviation:", stats[column + "_std"])


if len(results) == 2:

    mixed = results["Mixed Handheld"]
    stationary = results["Stationary Handheld"]

    print("\n" + "=" * 65)
    print("SENSOR VALUE COMPARISON")
    print("=" * 65)

    comparison_lines = []

    for column in sensor_columns:

        mixed_mean = mixed[column + "_mean"]
        stationary_mean = stationary[column + "_mean"]

        if stationary_mean != 0:
            difference = (
                (mixed_mean - stationary_mean)
                / stationary_mean
            ) * 100

            difference_text = round(difference, 2)

        else:
            difference_text = "Not calculable"

        line = (
            f"{column}: "
            f"Mixed mean = {mixed_mean}, "
            f"Stationary mean = {stationary_mean}, "
            f"Difference = {difference_text}%"
        )

        print(line)
        comparison_lines.append(line)

    # Save complete statistics as CSV.
    summary_df = pd.DataFrame(results).T
    csv_path = REPORT_DIR / "android_sensor_comparison.csv"
    summary_df.to_csv(csv_path)

    # Save readable text report.
    report_path = REPORT_DIR / "android_sensor_comparison.txt"

    with open(report_path, "w", encoding="utf-8") as report:

        report.write("ANDROID SENSOR COMPARISON REPORT\n")
        report.write("=" * 50 + "\n\n")

        report.write(
            "Recordings: Mixed Handheld and Stationary Handheld\n"
        )

        report.write(
            "Both recordings were collected using an Android phone "
            "held in the hand.\n\n"
        )

        for name, stats in results.items():

            report.write(name + "\n")
            report.write("-" * 40 + "\n")

            for key, value in stats.items():
                report.write(f"{key}: {value}\n")

            report.write("\n")

        report.write("MEAN VALUE COMPARISON\n")
        report.write("-" * 40 + "\n")

        for line in comparison_lines:
            report.write(line + "\n")

        report.write(
            "\nIMPORTANT LIMITATION:\n"
            "These recordings are small handheld baseline tests. "
            "They are not labelled road-condition recordings and "
            "must not be treated as pothole, speed-breaker, or "
            "normal-road training samples.\n"
        )

    print("\nReports saved successfully!")
    print("CSV:", csv_path)
    print("Text report:", report_path)

else:
    print("\nERROR: Both cleaned recording files are required.")

print("\nComparison analysis completed.")
