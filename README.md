# RoadWatch
## Secure Crowdsourced Road Quality Monitoring and Pothole Severity Detection System

**RoadWatch** is a crowdsourced road monitoring system that uses mobile sensor measurements, machine learning, geographical clustering and cryptographic techniques to identify and monitor road-quality issues.

The system collects road-related sensor readings, predicts road events, calculates pothole severity and displays reports on an interactive dashboard.

**Project tagline:** Making Roads Safer Through Smart Sensing and Secure Reporting.

---

## 1. Project Overview

Road damage, especially potholes, creates safety risks for commuters and increases vehicle maintenance costs. Traditional road inspection methods often depend on manual reporting and periodic surveys.

RoadWatch proposes a technology-based approach in which mobile devices collect sensor measurements and contribute road-condition information.

The system combines:

- Mobile accelerometer and gyroscope data.
- GPS-based geographical information.
- Random Forest classification.
- DBSCAN geographical clustering.
- Pothole Damage Index (PDI).
- SHA-256 data integrity hashing.
- RSA digital signatures.
- Interactive road monitoring dashboard.

The project supports both simulated sensor reports and raw Android sensor-data collection.

## 2. Main Objectives

1. Develop a crowdsourced road-quality monitoring system.
2. Detect road events using machine learning.
3. Store road reports and sensor readings in a structured database.
4. Group geographically related reports using DBSCAN.
5. Estimate pothole severity using a Pothole Damage Index.
6. Protect report integrity using cryptographic techniques.
7. Display road reports, clusters and analytics through an interactive dashboard.

## 3. System Architecture

The application follows a Flask-based architecture.

### Processing workflow

1. Sensor data is collected from a mobile device or generated for simulation.
2. The Random Forest model predicts the road-event category for compatible sensor inputs.
3. The Flask backend validates incoming reports.
4. Reports are stored in an SQLite database.
5. PDI calculates a severity score for eligible pothole reports.
6. DBSCAN groups geographically related reports.
7. Cryptographic verification checks report integrity.
8. The dashboard displays reports, maps, clusters and analytics.

### Architecture components

| Component | Technology |
|---|---|
| Frontend | HTML, CSS, JavaScript |
| Backend | Python, Flask |
| Database | SQLite |
| Machine Learning | Scikit-learn, Random Forest |
| Clustering | DBSCAN |
| Data Processing | Pandas |
| Security | SHA-256, RSA, Fernet |
| Mapping | Leaflet, OpenStreetMap |
| Visualization | Chart.js |
| Mobile Sensor Collection | Browser Geolocation and Motion APIs |

## 4. Features

### 4.1 Road Event Detection

A Random Forest classifier predicts three road-event categories:

- Normal road
- Speed breaker
- Pothole

The model uses acceleration magnitude, peak acceleration and gyroscope magnitude as input features.

### 4.2 Android Sensor Collection

The mobile sensor page collects available device measurements, including:

- Acceleration measurements.
- Gyroscope measurements.
- GPS coordinates.
- Timestamps.
- Device identification.

Raw Android readings are submitted to the backend and stored separately from classified road reports.

### 4.3 Geographical Clustering

DBSCAN groups geographically close road reports.

Current configuration:

- Distance threshold: 50 metres.
- Minimum samples: 2.
- Distance calculation: Haversine metric.

The clustering module also identifies unclustered reports, known as noise.

### 4.4 Pothole Damage Index

The Pothole Damage Index estimates pothole severity on a scale of 0–100.

The current heuristic calculation uses:

| Sensor feature | Weight |
|---|---:|
| Peak acceleration | 50% |
| Acceleration magnitude | 30% |
| Gyroscope magnitude | 20% |

The measurements are normalized using the configured feature ranges.

Severity categories:

| PDI score | Severity |
|---|---|
| 0–30 | Low |
| 31–60 | Medium |
| 61–100 | High |

PDI is a project-specific heuristic and is not a standardized civil-engineering damage measurement.

### 4.5 Cybersecurity

The backend includes:

- SHA-256 hashing for report integrity.
- RSA digital signatures and verification.
- Fernet encryption and decryption utility functions.
- Input validation.
- Environment-based configuration for sensitive values.

Report verification checks whether the stored report data matches its integrity hash and digital signature.

**Note:** Fernet functions are implemented, but database records are not currently encrypted at rest using Fernet.

### 4.6 Interactive Dashboard

The dashboard provides:

- Road monitoring map.
- Road report listings.
- Android sensor readings.
- DBSCAN cluster information.
- Severity analytics.
- Data integrity information.
- CSV report export.
- Interactive navigation.

Map layers include OpenStreetMap and satellite imagery.

---

## 5. Technology Stack

| Technology | Purpose |
|---|---|
| Python | Main programming language |
| Flask | Backend web framework |
| SQLite | Database |
| HTML5 | Frontend structure |
| CSS3 | Dashboard styling |
| JavaScript | Frontend functionality |
| Scikit-learn | Machine learning and clustering |
| Pandas | Data processing |
| Joblib | Model loading |
| Cryptography | RSA and Fernet operations |
| Matplotlib | Sensor data visualization |
| Leaflet | Interactive maps |
| Chart.js | Dashboard charts |

---

## 6. Project Structure

```text
SmartPotholeDetection/
│
├── backend/
│   ├── __init__.py
│   ├── database.py
│   ├── routes.py
│   ├── security.py
│   ├── clustering.py
│   └── pdi.py
│
├── data/
│   ├── raw/
│   └── processed/
│
├── docs/
│   └── API_CONTRACT.md
│
├── frontend/
│   ├── templates/
│   │   └── dashboard.html
│   └── static/
│       ├── css/
│       │   └── style.css
│       └── js/
│           └── dashboard.js
│
├── ml/
│
├── models/
│   └── random_forest_model.joblib
│
├── reports/
│
├── scripts/
│
├── secrets/
│
├── sensor_ml/
│   ├── generate_dataset.py
│   ├── train_model.py
│   ├── predict_event.py
│   ├── submit_report.py
│   ├── mobile_sensor.html
│   ├── preprocess_sensor_data.py
│   ├── segment_sensor_windows.py
│   ├── analyze_android_tests.py
│   ├── analyze_horizontal_test.py
│   ├── analyze_vertical_test.py
│   ├── compare_android_tests.py
│   └── visualize_android_tests.py
│
├── tests/
│
├── .env.example
├── .gitignore
├── app.py
├── config.py
├── requirements.txt
├── PROJECT_EXPLANATION.md
└── README.md
```

Some directories are reserved for additional development and may not currently contain files.

---

## 7. Installation and Setup

### Prerequisites

- Python 3.10 or later recommended.
- Git.
- Visual Studio Code or another Python IDE.
- A modern web browser.

### Step 1: Clone the repository

```bash
git clone https://github.com/lrakshathabhat1/SmartPotholeDetection.git
cd SmartPotholeDetection
```

### Step 2: Create a virtual environment

Windows PowerShell:

```powershell
python -m venv venv
```

### Step 3: Activate the environment

```powershell
.\venv\Scripts\Activate.ps1
```

### Step 4: Install dependencies

```powershell
pip install -r requirements.txt
```

### Step 5: Configure environment variables

Create a local `.env` file using `.env.example` as a reference.

Set a strong Flask secret key and configure any required cryptographic settings.

Do not upload `.env`, private keys or other secret credentials to GitHub.

### Step 6: Start the application

```powershell
python app.py
```

The Flask application initializes the SQLite database when it starts.

### Step 7: Open the application

Dashboard:

```text
http://127.0.0.1:5000/
```

Mobile sensor collection:

```text
http://127.0.0.1:5000/mobile
```

API base URL:

```text
http://127.0.0.1:5000/api
```

---

## 8. API Endpoints

The backend exposes the following endpoints.

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/health` | Backend health check |
| POST | `/api/reports` | Submit a road report |
| GET | `/api/reports` | Retrieve road reports |
| GET | `/api/reports/{id}` | Retrieve an individual report |
| GET | `/api/reports/{id}/verify` | Verify report integrity |
| GET | `/api/integrity/summary` | Retrieve integrity statistics |
| GET | `/api/analytics/summary` | Retrieve dashboard statistics |
| GET | `/api/analytics/severity` | Retrieve severity distribution |
| GET | `/api/reports/export` | Export reports as CSV |
| GET | `/api/clusters` | Retrieve DBSCAN clusters |
| POST | `/api/sensor-readings` | Submit raw sensor readings |
| GET | `/api/sensor-readings` | Retrieve stored sensor readings |

All API endpoints use JSON communication except file-export responses.

See `docs/API_CONTRACT.md` for the shared API conventions and request structure.

---

## 9. Machine Learning

The project uses a Random Forest classifier provided by Scikit-learn.

### Input features

1. Acceleration magnitude.
2. Peak acceleration.
3. Gyroscope magnitude.

### Output classes

- Normal.
- Speed breaker.
- Pothole.

The model is stored as a Joblib file and loaded by `sensor_ml/predict_event.py`.

### Dataset and evaluation

The generated training dataset contains 900 simulated samples, with 300 samples for each event category.

The model achieved approximately 98.33% accuracy on its held-out simulated test split.

This result measures performance on the generated dataset. It must not be interpreted as validated real-world road-event detection accuracy.

---

## 10. Testing and Validation

The following integration checks have been performed:

| Test | Result |
|---|---|
| Flask health endpoint | Passed |
| Reports API | Passed |
| Analytics APIs | Passed |
| DBSCAN API | Passed |
| Android sensor-reading API | Passed |
| Random Forest prediction | Passed on simulated inputs |
| Report submission | Passed |
| PDI calculation | Passed |
| SHA-256 verification | Passed |
| RSA signature verification | Passed |
| Dashboard integration | Passed |
| Map and cluster display | Passed |

A submitted test report was successfully verified with valid hash, valid digital signature and valid overall integrity status.

---

## 11. Current Limitations

- The Random Forest model is trained using simulated data and requires validation with a sufficiently large, labelled real-world road dataset.
- Raw Android sensor readings are collected and stored, but they are not yet validated as inputs to the current classifier.
- Android sensor units and feature scales require calibration before real-device classification.
- PDI is a heuristic index and requires real-world validation.
- DBSCAN groups reports based on geographical proximity. Multiple reports at the same coordinates do not necessarily represent multiple physical potholes.
- Fernet encryption utilities exist, but database encryption at rest is not integrated.
- The application is currently intended for local development and demonstration, not unrestricted production deployment.

---

## 12. Team Contributions

The project is divided into four technical areas:

| Member | Responsibility |
|---|---|
| Member 1 | Frontend development and integration |
| Member 2 | Sensor collection and machine learning |
| Member 3 | Backend APIs, database and cybersecurity |
| Member 4 | Originally assigned clustering and severity; implementation integrated by Member 3 |

The current implementation includes integrated contributions across the four project areas.

---

## 13. Future Enhancements

- Collect and label real-world road sensor datasets.
- Calibrate sensor measurements across different Android devices.
- Improve event classification using real-world training data.
- Integrate validated real-time sensor classification.
- Add user authentication and role-based access control.
- Integrate Fernet encryption into appropriate database storage.
- Improve duplicate-report detection and geographical clustering.
- Validate PDI against actual road-condition assessments.
- Deploy the application using a production-ready server.

---

## 14. Conclusion

RoadWatch demonstrates an integrated approach to crowdsourced road-quality monitoring by combining mobile sensor collection, machine learning, geographical clustering, severity estimation and cryptographic integrity verification.

The system provides a working prototype for collecting and managing road-condition reports and presenting them through an interactive dashboard.

The project establishes a foundation for future development using larger real-world datasets, calibrated sensor measurements and validated road-condition assessment methods.

---

**Project:** SmartPotholeDetection  
**Application Name:** RoadWatch  
**Backend:** Flask  
**Database:** SQLite  
**Repository:** https://github.com/lrakshathabhat1/SmartPotholeDetection

**Empowering safer roads through intelligent monitoring.**
