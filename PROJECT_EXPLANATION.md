# ROADWATCH — PROJECT EXPLANATION
## Secure Crowdsourced Road Quality Monitoring and Pothole Severity Detection System

## 1. Introduction

RoadWatch is a crowdsourced road-quality monitoring system designed to identify road abnormalities using mobile device sensors, machine learning and geographical analysis.

The system collects sensor measurements such as acceleration, gyroscope readings and GPS coordinates. These measurements can be used to identify road events and generate reports.

The reports are processed by a Flask backend, stored in an SQLite database, analysed using DBSCAN and assigned a severity score using the Pothole Damage Index (PDI).

Cryptographic techniques are used to verify the integrity and authenticity of submitted reports.

The results are displayed on an interactive web dashboard.

## 2. Problem Statement

Potholes and damaged roads create difficulties for commuters, increase vehicle maintenance costs and may cause accidents.

Traditional road inspection methods depend heavily on manual surveys and complaints. These methods may not provide continuous monitoring or timely information about road conditions.

Therefore, a system is needed that can collect road-condition information using mobile sensors, organize reports geographically, estimate pothole severity and provide a centralized monitoring interface.

## 3. Proposed Solution

RoadWatch provides a centralized platform for crowdsourced road-condition monitoring.

The proposed system uses:

1. Mobile device sensors to collect acceleration and gyroscope measurements.
2. GPS to associate measurements with geographical locations.
3. Random Forest to classify compatible sensor inputs.
4. Flask APIs to receive and process reports.
5. SQLite to store reports and raw sensor readings.
6. DBSCAN to group geographically close reports.
7. PDI to estimate pothole severity.
8. Cryptographic techniques to verify report integrity.
9. A dashboard to display maps, statistics and reports.

## 4. System Modules

### Module 1: Mobile Sensor Data Collection

The mobile sensor page collects measurements available through browser sensor APIs.

The collected information includes:

- Acceleration measurements.
- Gyroscope measurements.
- GPS coordinates.
- Device ID.
- Timestamp.

The collected raw measurements are submitted to the backend using HTTP POST requests.

The application provides a separate API for raw sensor readings so that collected measurements can be stored without automatically classifying them.

### Module 2: Machine Learning-Based Event Detection

The project uses a Random Forest classification algorithm.

Random Forest is an ensemble machine learning algorithm that combines predictions from multiple decision trees.

The model uses three input features:

1. Acceleration magnitude.
2. Peak acceleration.
3. Gyroscope magnitude.

It predicts one of three classes:

- Normal road.
- Speed breaker.
- Pothole.

The trained model is stored using Joblib and loaded during prediction.

The current training dataset contains 900 simulated samples:

| Event category | Samples |
|---|---:|
| Normal | 300 |
| Speed breaker | 300 |
| Pothole | 300 |
| Total | 900 |

The model achieved approximately 98.33% accuracy on its held-out simulated test data.

This accuracy is specific to the generated dataset and does not represent validated real-world performance.

### Module 3: Backend and Database

The backend is developed using Python and Flask.

It provides REST APIs for:

- Submitting road reports.
- Retrieving reports.
- Retrieving individual reports.
- Verifying report integrity.
- Retrieving analytics.
- Retrieving DBSCAN clusters.
- Submitting raw sensor readings.
- Retrieving raw sensor readings.
- Exporting reports as CSV.

SQLite is used as the database.

The database contains two primary tables:

**road_reports**

Stores classified road-event information, including:

- Report ID.
- Device ID.
- Timestamp.
- Latitude and longitude.
- Acceleration magnitude.
- Peak acceleration.
- Gyroscope magnitude.
- Event type.
- Model confidence.
- Source.
- PDI score.
- Severity level.
- Integrity hash.
- Digital signature.
- Verification status.

**sensor_readings**

Stores raw Android sensor measurements separately from classified reports.

This separation allows the project to collect and analyse raw sensor information without treating every reading as a confirmed road event.

### Module 4: DBSCAN Geographical Clustering

DBSCAN stands for Density-Based Spatial Clustering of Applications with Noise.

It is an unsupervised machine learning algorithm that groups closely located data points.

In RoadWatch, DBSCAN is applied to geographical coordinates to identify groups of nearby road reports.

Current parameters:

- Epsilon distance: 50 metres.
- Minimum samples: 2.
- Distance metric: Haversine.
- Earth radius used for distance conversion: approximately 6,371,000 metres.

The algorithm produces:

- Cluster IDs.
- Cluster centres.
- Number of reports in each cluster.
- Report IDs belonging to each cluster.
- Noise reports that do not belong to a cluster.

The purpose is to identify geographical areas receiving repeated road-condition reports.

Important: Multiple reports at identical coordinates may represent repeated observations of one location, not necessarily multiple distinct potholes.

### Module 5: Pothole Damage Index

The Pothole Damage Index estimates the severity of a pothole using sensor measurements.

The project uses three factors:

| Parameter | Weight |
|---|---:|
| Peak acceleration | 50% |
| Acceleration magnitude | 30% |
| Gyroscope magnitude | 20% |

Each parameter is normalized to a scale of 0–100 using configured minimum and maximum values.

The weighted values are combined to calculate the final PDI.

Severity categories:

| PDI | Severity |
|---|---|
| 0–30 | Low |
| 31–60 | Medium |
| 61–100 | High |

Example:

A report with the following measurements:

- Acceleration magnitude: 16.9764 m/s².
- Peak acceleration: 21.012087 m/s².
- Gyroscope magnitude: 1.502377 rad/s.

Produces approximately:

- PDI: 51.23.
- Severity: Medium.

The PDI is a project-specific heuristic and requires real-world calibration and validation before being treated as an engineering standard.

### Module 6: Cybersecurity and Data Integrity

RoadWatch implements cryptographic mechanisms to protect submitted reports.

**SHA-256 hashing**

SHA-256 generates a fixed-length hash from report data.

The generated hash is stored with the report and later recalculated during verification.

If the report data changes, the recalculated hash will differ.

**RSA digital signatures**

RSA is used to generate and verify digital signatures.

The private key signs the report data, while the corresponding public key verifies the signature.

This helps detect unauthorized modifications to signed report data.

**Fernet encryption**

The project includes Fernet encryption and decryption utility functions.

These functions can be used to protect sensitive information, but database encryption at rest has not yet been integrated.

**Input validation**

The Flask backend validates incoming report and sensor data before processing and storage.

### Module 7: Frontend Dashboard

The frontend uses HTML, CSS and JavaScript.

The dashboard includes:

- Road monitoring map.
- Road reports.
- Android sensor data.
- DBSCAN clusters.
- Analytics.
- Data integrity information.
- CSV export.
- Settings.

Leaflet is used to display geographical information.

OpenStreetMap and satellite imagery provide map layers.

Chart.js is used for graphical analytics.

The dashboard retrieves information from the Flask APIs and displays updated report and sensor information.

## 5. Overall System Workflow

1. A mobile device collects available sensor readings.
2. Compatible sensor measurements are supplied to the Random Forest model.
3. The model predicts the road-event category.
4. The report is submitted to the Flask backend.
5. The backend validates the incoming data.
6. The report is stored in SQLite.
7. PDI calculates severity for eligible pothole reports.
8. SHA-256 hashing and RSA signatures support integrity verification.
9. DBSCAN groups geographically close reports.
10. The dashboard displays reports, clusters and analytics.

Raw Android sensor collection is a separate workflow. Those readings are stored without being automatically classified by the current model.

## 6. Example Demonstration

A simulated pothole report was submitted through the ML-to-backend integration.

Input measurements:

- Acceleration magnitude: 17.0 m/s².
- Peak acceleration: 21.0 m/s².
- Gyroscope magnitude: 1.5 rad/s.

Random Forest prediction:

- Event: Pothole.
- Confidence: 99.50%.

Backend response:

- Report ID: 7.
- PDI: 51.22.
- Severity: Medium.
- Digital signature generated: Yes.

Integrity verification:

- Hash valid: True.
- Signature valid: True.
- Overall integrity valid: True.
- Verification status: Verified.

This demonstrates the simulated ML prediction, backend submission, severity calculation and cryptographic verification workflow.

## 7. Technologies Used

| Technology | Application |
|---|---|
| Python | Backend and data processing |
| Flask | REST API |
| SQLite | Database |
| HTML | Frontend structure |
| CSS | Frontend styling |
| JavaScript | Dashboard functionality |
| Scikit-learn | Random Forest and DBSCAN |
| Pandas | Dataset processing |
| Joblib | Model persistence |
| Cryptography | SHA-256, RSA and Fernet |
| Leaflet | Interactive maps |
| Chart.js | Analytics visualization |
| Matplotlib | Sensor graphs |

## 8. Current Limitations

1. The machine learning model uses simulated training data.
2. Real-world model performance has not been established.
3. Android raw sensor measurements require calibration before being used by the current classifier.
4. PDI weights and thresholds are heuristic.
5. Geographical clustering does not independently establish the number of unique physical potholes.
6. Fernet encryption is not integrated into database storage.
7. The current application is a development prototype and requires additional security controls before production deployment.

## 9. Future Scope

- Collect real-world labelled sensor datasets.
- Calibrate sensors across different Android devices.
- Improve machine learning classification using real road data.
- Integrate validated live sensor classification.
- Add user authentication and access control.
- Integrate encryption for sensitive database information.
- Improve geographical duplicate detection.
- Validate PDI against actual road-condition measurements.
- Deploy the application on a production server.

## 10. Conclusion

RoadWatch demonstrates how mobile sensing, machine learning, geographical clustering, severity estimation and cryptographic verification can be integrated into a crowdsourced road-quality monitoring platform.

The project provides a functional prototype for collecting road-condition information, organizing geographical reports, estimating severity and displaying the results through an interactive dashboard.

It can be further improved through real-world sensor datasets, calibration, validation and production-level security.

**Project Name:** SmartPotholeDetection  
**Application Name:** RoadWatch  
**Project Domain:** Machine Learning, IoT, Web Development and Cybersecurity