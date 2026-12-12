
"""
Pothole Damage Index (PDI)

Prototype heuristic based on simulated sensor measurements.
This is not a scientifically validated road-damage standard.
"""


def normalize(value, minimum, maximum):
    """Convert a sensor measurement into a score between 0 and 100."""
    if maximum <= minimum:
        return 0.0

    score = ((float(value) - minimum) / (maximum - minimum)) * 100
    return max(0.0, min(100.0, score))


def calculate_pdi(
    acceleration_magnitude,
    peak_acceleration,
    gyroscope_magnitude
):
    """
    Calculate PDI using weighted sensor measurements.

    Peak acceleration:       50%
    Acceleration magnitude:  30%
    Gyroscope magnitude:     20%
    """

    peak_score = normalize(peak_acceleration, 14.665, 26.509)

    acceleration_score = normalize(
        acceleration_magnitude, 11.241, 22.859
    )

    gyroscope_score = normalize(
        gyroscope_magnitude, 0.257, 2.845
    )

    pdi = (
        0.5 * peak_score
        + 0.3 * acceleration_score
        + 0.2 * gyroscope_score
    )

    pdi = round(pdi, 2)

    if pdi <= 30:
        severity = "low"
    elif pdi <= 60:
        severity = "medium"
    else:
        severity = "high"

    return {
        "pdi": pdi,
        "severity": severity,
        "component_scores": {
            "peak_acceleration": round(peak_score, 2),
            "acceleration_magnitude": round(acceleration_score, 2),
            "gyroscope_magnitude": round(gyroscope_score, 2)
        }
    }
