
import math
from sklearn.cluster import DBSCAN


# Earth's average radius in meters
EARTH_RADIUS_METERS = 6371000


def cluster_pothole_reports(
    reports,
    eps_meters=50,
    min_samples=2
):
    """
    Group nearby pothole reports using DBSCAN.

    eps_meters:
        Maximum distance between nearby reports.

    min_samples:
        Minimum number of reports required to form a cluster.

    Uses the Haversine distance metric because GPS coordinates
    represent locations on the Earth's surface.
    """

    if not reports:
        return {
            "total_reports": 0,
            "clustered_reports": 0,
            "noise_reports": [],
            "clusters": [],
            "parameters": {
                "distance_threshold_meters": eps_meters,
                "minimum_reports": min_samples
            }
        }

    # Convert GPS coordinates from degrees to radians.
    coordinates = [
        [
            math.radians(float(report["latitude"])),
            math.radians(float(report["longitude"]))
        ]
        for report in reports
    ]

    # Convert the distance threshold from meters to radians.
    eps_radians = eps_meters / EARTH_RADIUS_METERS

    model = DBSCAN(
        eps=eps_radians,
        min_samples=min_samples,
        metric="haversine",
        algorithm="ball_tree"
    )

    labels = model.fit_predict(coordinates)

    clusters = {}
    noise_reports = []

    # Convert DBSCAN labels into readable cluster information.
    for index, label in enumerate(labels):
        report = dict(reports[index])

        if label == -1:
            noise_reports.append(report)
            continue

        if label not in clusters:
            clusters[label] = []

        clusters[label].append(report)

    result_clusters = []

    # Assign simple cluster IDs starting from 1.
    for cluster_number, (label, cluster_reports) in enumerate(
        sorted(clusters.items()),
        start=1
    ):
        average_latitude = sum(
            float(report["latitude"])
            for report in cluster_reports
        ) / len(cluster_reports)

        average_longitude = sum(
            float(report["longitude"])
            for report in cluster_reports
        ) / len(cluster_reports)

        result_clusters.append({
            "cluster_id": cluster_number,
            "report_count": len(cluster_reports),
            "center_latitude": round(average_latitude, 7),
            "center_longitude": round(average_longitude, 7),
            "report_ids": [
                report["report_id"]
                for report in cluster_reports
            ],
            "reports": cluster_reports
        })

    clustered_count = sum(
        cluster["report_count"]
        for cluster in result_clusters
    )

    return {
        "total_reports": len(reports),
        "clustered_reports": clustered_count,
        "noise_reports": noise_reports,
        "clusters": result_clusters,
        "parameters": {
            "distance_threshold_meters": eps_meters,
            "minimum_reports": min_samples
        }
    }
