# RoadWatch
## Secure Crowdsourced Road Quality Monitoring and Pothole Severity Detection System

**RoadWatch** is a crowdsourced road-quality monitoring system that combines mobile sensor collection, machine learning, geographical clustering, pothole severity estimation and cryptographic security to monitor road conditions.

The application collects road-related sensor readings and geotagged road photographs, processes road reports, estimates pothole severity and presents the information through an interactive municipal monitoring dashboard.

**Project tagline:** Making Roads Safer Through Smart Sensing and Secure Reporting.

---

## 1. Project Overview

Road damage, particularly potholes, creates safety risks for commuters and increases vehicle maintenance costs. Traditional road inspection methods often depend on manual reporting and periodic surveys.

RoadWatch proposes a technology-based approach in which mobile devices contribute sensor measurements and road photographs to a centralized road-monitoring system.

The system combines:

- Mobile accelerometer and gyroscope data collection.
- GPS-based geographical information.
- Random Forest road-event classification.
- DBSCAN geographical clustering.
- Pothole Damage Index (PDI).
- SHA-256 report integrity hashing.
- RSA digital signatures and verification.
- Geotagged road photograph management.
- Municipal employee authentication.
- Interactive dashboard and analytical visualizations.

The application supports simulated road reports and raw Android sensor-data collection.

## 2. Main Objectives

1. Develop a crowdsourced road-quality monitoring system.
2. Detect road events using machine learning.
3. Collect and store mobile sensor readings.
4. Allow users to submit geotagged road photographs.
5. Group geographically related road reports using DBSCAN.
6. Estimate pothole severity using a Pothole Damage Index.
7. Protect report integrity using cryptographic techniques.
8. Provide authenticated municipal employees with a road-monitoring dashboard.
9. Display reports, photographs, clusters and analytics through interactive maps and visualizations.

## 3. System Architecture

RoadWatch follows a Flask-based application architecture.

### Processing workflow

1. Sensor measurements are collected from a mobile device or generated through simulation.
2. The Random Forest model predicts road-event categories for compatible sensor inputs.
3. The Flask backend validates incoming road reports.
4. Reports and sensor readings are stored in an SQLite database.
5. PDI calculates a severity score for eligible pothole reports.
6. DBSCAN groups geographically related reports.
7. SHA-256 hashes and RSA digital signatures support report-integrity verification.
8. Geotagged road photographs are stored and displayed in the photo gallery.
9. Authenticated municipal employees access reports, photographs, maps and analytics through the dashboard.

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
| Satellite Map | Esri imagery |
| Visualization | Chart.js |
| Mobile Sensor Collection | Browser Geolocation and Motion APIs |
| Photo Processing | Pillow and image metadata extraction |

## 4. Main Features

### 4.1 Road Event Detection

A Random Forest classifier predicts three road-event categories:

- Normal road
- Speed breaker
- Pothole

The model uses three input features:

- Acceleration magnitude
- Peak acceleration
- Gyroscope magnitude

The trained model is saved using Joblib and loaded by the prediction module.

### 4.2 Android Sensor Collection

The mobile sensor page collects available device measurements, including:

- Acceleration measurements.
- Gyroscope measurements.
- GPS coordinates.
- Timestamps.
- Device identification.

Raw Android sensor readings are submitted to the backend and stored separately from classified road reports.

The mobile sensor page is available at:

`http://127.0.0.1:5000/mobile`

### 4.3 Geotagged Road Photo Management

RoadWatch includes a road-photo management module.

Features include:

- Road photograph uploads.
- Capture-location extraction using available EXIF GPS metadata.
- Device GPS capture support through the mobile browser workflow.
- Separate storage of capture and upload information.
- Photo gallery with location and timestamp details.
- Photo status filtering.
- Map integration to locate photographs.
- Photo deletion by authenticated municipal employees.

The system distinguishes between photo capture location and upload location. It does not automatically assume that the location where a photograph is uploaded is where it was captured.

**Important:** EXIF metadata and device GPS information are reported as location evidence, not guaranteed proof of authenticity.

Road-photo severity is not automatically assessed unless an associated road report provides that information.

### 4.4 Geographical Clustering

DBSCAN groups geographically close road reports.

Current configuration:

- Distance threshold: 50 metres.
- Minimum samples: 2.
- Distance calculation: Haversine metric.

The clustering module identifies geographical clusters and unclustered reports, known as noise.

This helps identify areas where multiple reports have been submitted.

### 4.5 Pothole Damage Index (PDI)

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

PDI is calculated for eligible pothole reports with the required sensor measurements.

### 4.6 Cybersecurity and Data Integrity

The backend includes:

- SHA-256 hashing for report integrity.
- RSA digital signatures and verification.
- Fernet encryption and decryption utility functions.
- Input validation.
- Authenticated access to protected dashboard APIs.
- Environment-based configuration for sensitive values.
- CSV export protection against spreadsheet formula injection.

Report verification checks whether stored report data matches its integrity hash and digital signature.

**Note:** Fernet utility functions are implemented, but database records are not currently encrypted at rest using Fernet.

### 4.7 Municipal Employee Dashboard

RoadWatch provides an authenticated dashboard for municipal monitoring.

Dashboard features include:

- Road monitoring map.
- Road report listings.
- Road-photo gallery.
- Photo status filters.
- Photo location navigation on the map.
- Android sensor readings.
- DBSCAN cluster information.
- Pothole severity analytics.
- Data integrity information.
- CSV report export.
- Interactive navigation.

The map supports OpenStreetMap street layers and Esri satellite imagery.

### 4.8 Authentication

The application includes employee login and protected dashboard access.

Unauthenticated users are redirected to the login page when accessing protected dashboard pages. Protected API endpoints require authentication.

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
| Pillow | Image processing |
| Matplotlib | Sensor data visualization |
| Leaflet | Interactive maps |
| Chart.js | Dashboard charts |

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
│   ├── pdi.py
│   └── photo_utils.py
│
├── data/
│   └── raw/
│       └── sensor_dataset.csv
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
├── models/
│   └── random_forest_model.joblib
│
├── sensor_ml/
│   ├── generate_dataset.py
│   ├── inspect_dataset.py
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
├── .env.example
├── .gitignore
├── app.py
├── config.py
├── requirements.txt
├── PROJECT_EXPLANATION.md
└── README.md
```

Additional runtime directories, such as the SQLite database and uploaded road photographs, are created or populated during application use. Local experimental files and generated test outputs are excluded from version control.

## 7. Installation and Setup

### Prerequisites

- Python 3.10 or later.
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

Configure a strong Flask secret key and any required cryptographic settings.

Do not upload `.env`, private keys or other secret credentials to GitHub.

### Step 6: Start the application

```powershell
python app.py
```

The Flask application initializes the SQLite database when it starts.

### Step 7: Open the application

Login page:

```text
http://127.0.0.1:5000/login
```

Dashboard after successful employee login:

```text
http://127.0.0.1:5000/dashboard
```

Mobile sensor collection:

```text
http://127.0.0.1:5000/mobile
```

API base URL:

```text
http://127.0.0.1:5000/api
```

**Mobile access note:** Browser sensor and location permissions may require HTTPS or localhost, depending on the device and browser. A secure tunnel can be used for testing from a separate mobile device.

## 8. API Endpoints

The backend exposes the following API endpoints.

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/health` | Backend health check |
| POST | `/api/reports` | Submit a road report |
| GET | `/api/reports` | Retrieve road reports |
| GET | `/api/reports/{id}` | Retrieve an individual report |
| GET | `/api/reports/{id}/verify` | Verify report integrity |
| GET | `/api/reports/export` | Export reports as CSV |
| GET | `/api/integrity/summary` | Retrieve integrity statistics |
| GET | `/api/analytics/summary` | Retrieve dashboard statistics |
| GET | `/api/analytics/severity` | Retrieve severity distribution |
| GET | `/api/clusters` | Retrieve DBSCAN clusters |
| POST | `/api/sensor-readings` | Submit raw sensor readings |
| GET | `/api/sensor-readings` | Retrieve stored sensor readings |
| POST | `/api/mobile-demo/analyze` | Analyze mobile demonstration input |
| POST | `/api/road-photos` | Upload a road photograph |
| GET | `/api/road-photos` | Retrieve road photographs |
| GET | `/api/road-photos/{id}/image` | Retrieve a photograph |
| DELETE | `/api/road-photos/{id}` | Delete a road photograph |

Protected endpoints require authentication.

All API endpoints use JSON communication except file-export and image responses.

See `docs/API_CONTRACT.md` for shared API conventions and request structures.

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

### Dataset

The reproducible training dataset is stored at:

`data/raw/sensor_dataset.csv`

Dataset details:

| Category | Number of samples |
|---|---:|
| Normal | 300 |
| Speed breaker | 300 |
| Pothole | 300 |
| **Total** | **900** |

All 900 training samples are simulated.

### Model training

The training script is:

```powershell
python sensor_ml/train_model.py
```

The trained model is saved as:

`models/random_forest_model.joblib`

The Random Forest configuration uses 200 estimators and a stratified 80/20 train-test split.

The model previously achieved approximately 98.33% accuracy on its held-out simulated test split.

This result measures performance on generated data. It must not be interpreted as validated real-world road-event detection accuracy.

## 10. Testing and Validation

The following integration checks have been performed during development.

| Test | Result |
|---|---|
| Flask health endpoint | Passed |
| Mobile page availability | Passed |
| Employee login and authentication | Passed |
| Protected API access | Passed |
| Report submission and validation | Passed |
| Analytics APIs | Passed |
| DBSCAN API | Passed |
| Android sensor-reading API | Passed |
| Random Forest model loading | Passed |
| Random Forest prediction on simulated inputs | Passed |
| PDI calculation | Passed |
| SHA-256 verification | Passed |
| RSA signature verification | Passed |
| CSV export | Passed |
| Road photo upload and display | Passed |
| Road photo map location | Passed |
| Road photo deletion | Passed |
| Dashboard integration | Passed |

A submitted test report was successfully verified with a valid hash, valid digital signature and valid overall integrity status.

These checks establish functional integration for the tested scenarios; they do not constitute production-scale or real-world field validation.

## 11. Current Limitations

- The Random Forest model is trained using simulated data and requires validation with a sufficiently large, labelled real-world road dataset.
- Raw Android sensor readings are collected and stored, but they are not yet validated as inputs to the current classifier.
- Android sensor units and feature scales require calibration before real-device classification.
- PDI is a heuristic index and requires real-world validation.
- DBSCAN groups reports based on geographical proximity. Multiple reports at the same coordinates do not necessarily represent multiple physical potholes.
- EXIF metadata and device GPS information are not guaranteed proof of a photograph's authenticity.
- Fernet encryption utilities exist, but database encryption at rest is not integrated.
- The application is currently intended for local development and demonstration, not unrestricted production deployment.

## 12. Team Contributions

The project is divided into four technical areas.

| Member | Responsibility |
|---|---|
| Member 1 | Frontend development and integration |
| Member 2 | Sensor collection and machine learning |
| Member 3 | Backend APIs, database and cybersecurity |
| Member 4 | Geographical clustering and Pothole Damage Index |

The final application integrates the frontend, backend, sensor, machine-learning, clustering, severity and photo-management modules.

## 13. Future Enhancements

- Collect and label real-world road sensor datasets.
- Calibrate sensor measurements across different Android devices.
- Improve event classification using real-world training data.
- Integrate validated real-time sensor classification.
- Improve duplicate-report detection and geographical clustering.
- Validate PDI against actual road-condition assessments.
- Integrate Fernet encryption into appropriate database storage.
- Improve photograph authenticity and road-content verification.
- Deploy the application using a production-ready server.

## 14. Conclusion

RoadWatch demonstrates an integrated approach to crowdsourced road-quality monitoring by combining mobile sensor collection, machine learning, geographical clustering, severity estimation, geotagged road photographs and cryptographic integrity verification.

The system provides a working prototype for collecting and managing road-condition reports and presenting them through an authenticated interactive dashboard.

The project establishes a foundation for future development using larger real-world datasets, calibrated sensor measurements and validated road-condition assessment methods.

---

**Project:** SmartPotholeDetection  
**Application Name:** RoadWatch  
**Backend:** Flask  
**Database:** SQLite  
**Repository:** https://github.com/lrakshathabhat1/SmartPotholeDetection

**Empowering safer roads through intelligent monitoring.**