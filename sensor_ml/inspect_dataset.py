
import pandas as pd

# Load the generated sensor dataset
file_path = "data/raw/sensor_dataset.csv"
df = pd.read_csv(file_path)

print("\n========== DATASET INFORMATION ==========")

print("\nFirst 10 records:")
print(df.head(10).to_string(index=False))

print("\nDataset shape:")
print(df.shape)

print("\nColumn names:")
print(df.columns.tolist())

print("\nMissing values:")
print(df.isnull().sum())

print("\nEvent type distribution:")
print(df["event_type"].value_counts())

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

print("\nData source distribution:")
print(df["source"].value_counts())

print("\nDataset inspection completed!")
