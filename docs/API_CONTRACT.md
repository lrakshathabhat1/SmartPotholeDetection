# Common API Contract
## Secure Crowdsourced Road Quality Monitoring and Pothole Severity Detection System

**Project:** SmartPotholeDetection  
**Backend:** Flask (Python)  
**Database:** SQLite  
**Frontend:** HTML, CSS, JavaScript  
**Map:** Leaflet + OpenStreetMap  
**API Format:** JSON  
**API Base URL (local):** `http://127.0.0.1:5000/api`

---

## 1. Purpose

This document defines the common API endpoints, request formats, response formats and data field names used by all four project members.

Every member must follow this contract while developing their assigned module so that all components can be integrated smoothly.

## 2. Team Responsibilities

| Member | Responsibility | Main Contribution |
|---|---|---|
| Member 1 | Frontend & Integration | Dashboard, map, charts and API integration |
| Member 2 | Sensors & Machine Learning | Sensor collection, preprocessing and event prediction |
| Member 3 | Backend, Database & Security | Flask APIs, SQLite and cryptographic security |
| Member 4 | Clustering & Severity | DBSCAN clustering, PDI and analytics |

## 3. Common Data Standards

All team members must follow these conventions:

- API communication must use JSON.
- Latitude and longitude must use decimal degrees.
- Acceleration values must use m/s².
- Gyroscope magnitude must use rad/s.
- Confidence must be a decimal between 0 and 1.
- Timestamps must use ISO 8601 format, preferably UTC.
- IDs must be unique.
- Missing optional values must be represented as `null`, not arbitrary text.
- Simulated data must be clearly identified using `"source": "simulation"`.

### Allowed event types

- `normal`
- `speed_breaker`
- `pothole`

### Allowed data sources

- `live`
- `simulation`

## 4. Standard Sensor Report Format

Member 2 must use this structure when sending a detected road event to the backend.

### POST `/api/reports`

**Request body:**

```json
{
  "device_id": "DEVICE_001",
  "timestamp": "2026-12-11T10:30:00Z",
  "latitude": 13.9299,
  "longitude": 75.5681,
  "acceleration_magnitude": 15.2,
  "peak_acceleration": 18.4,
  "gyroscope_magnitude": 2.1,
  "event_type": "pothole",
  "confidence": 0.91,
  "source": "simulation"
}
```

**Expected response (example):**

```json
{
  "success": true,
  "message": "Report submitted successfully",
  "data": {
    "report_id": 1,
    "verification_status": "pending"
  }
}
```

Member 3 is responsible for validating, securing and storing the submitted report.

## 5. API Endpoints

### 5.1 Backend health

**GET `/api/health`**

Checks whether the backend is running.

Example response:

```json
{
  "success": true,
  "message": "Backend is running"
}
```

### 5.2 Submit a road report

**POST `/api/reports`**

Accepts a new sensor-generated road event.

Responsible member: Member 3.

### 5.3 Retrieve all reports

**GET `/api/reports`**

Returns road reports stored in the database.

Optional query parameters:

- `event_type` – Filter by normal, speed_breaker or pothole.
- `severity` – Filter by severity.
- `source` – Filter by live or simulation.

Example:

`GET /api/reports?event_type=pothole&severity=high`

### 5.4 Retrieve an individual report

**GET `/api/reports/{report_id}`**

Returns the details of one report.

Example:

`GET /api/reports/1`

### 5.5 Retrieve pothole clusters

**GET `/api/clusters`**

Returns geographically grouped road events calculated using DBSCAN.

Responsible member: Member 4, with integration through Member 3's backend.

Example response:

```json
{
  "success": true,
  "data": [
    {
      "cluster_id": 1,
      "latitude": 13.9299,
      "longitude": 75.5681,
      "report_count": 8,
      "severity_score": 78,
      "severity_level": "high"
    }
  ]
}
```

### 5.6 Dashboard summary

**GET `/api/analytics/summary`**

Returns statistics required by the frontend dashboard.

Example response:

```json
{
  "success": true,
  "data": {
    "total_reports": 120,
    "total_potholes": 65,
    "total_clusters": 12,
    "high_severity_count": 18,
    "medium_severity_count": 27,
    "low_severity_count": 20
  }
}
```

### 5.7 Severity distribution

**GET `/api/analytics/severity`**

Returns the number of reports in each severity category.

Example response:

```json
{
  "success": true,
  "data": {
    "low": 20,
    "medium": 27,
    "high": 18
  }
}
```

### 5.8 Export reports

**GET `/api/reports/export`**

Exports report data for downloading, preferably in CSV format.

Responsible member: Member 3, with frontend integration by Member 1.

## 6. Standard Report Response Format

When reports are retrieved, the backend should return a consistent structure.

Example:

```json
{
  "report_id": 1,
  "device_id": "DEVICE_001",
  "timestamp": "2026-12-11T10:30:00Z",
  "latitude": 13.9299,
  "longitude": 75.5681,
  "event_type": "pothole",
  "confidence": 0.91,
  "source": "simulation",
  "severity_score": 78,
  "severity_level": "high",
  "verification_status": "pending"
}
```

The `severity_score` and `severity_level` are calculated by the clustering and severity module. They may be `null` until processing is complete.

## 7. Pothole Damage Index (PDI)

Member 4 is responsible for calculating the Pothole Damage Index.

The score must be between 0 and 100.

Proposed severity categories:

| PDI Score | Severity |
|---|---|
| 0–30 | Low |
| 31–60 | Medium |
| 61–100 | High |

The final calculation formula and the weights assigned to its factors must be agreed upon by Members 3 and 4 before implementation.

The dashboard will display the score, severity category and corresponding map marker.

## 8. Standard Error Response

All API errors should follow a consistent format.

Example:

```json
{
  "success": false,
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Invalid latitude value"
  }
}
```

Suggested HTTP status codes:

| Status | Meaning |
|---|---|
| 200 | Successful request |
| 201 | Resource created |
| 400 | Invalid request data |
| 404 | Resource not found |
| 409 | Duplicate or conflicting request |
| 500 | Internal server error |

## 9. Security Requirements

Member 3 is responsible for implementing:

1. SHA-256 hashing for data integrity.
2. Fernet encryption for sensitive stored information where required.
3. RSA digital signatures and verification.
4. Input validation and sanitization.
5. Secure handling of private keys and environment variables.

Private keys and secret credentials must never be exposed to the frontend or committed to GitHub.

## 10. Integration Rules

1. All members must use the endpoint names and field names defined in this document.
2. Members must not independently rename shared fields or endpoints.
3. Changes to the contract must be discussed with the team before implementation.
4. Each member must test their module before creating a Pull Request.
5. Changes must be pushed to individual feature branches.
6. The team leader reviews and merges changes into `main`.
7. Simulated data must be labelled clearly and must not be presented as real sensor observations.

## 11. Final Integration Flow

1. Member 2 collects sensor data and predicts road events.
2. Member 3 validates, secures and stores reports.
3. Member 4 groups reports using DBSCAN and calculates PDI.
4. Member 1 displays reports, clusters, severity and analytics on the dashboard.

**All four modules must follow this shared API contract to ensure successful integration.**

---

**Document Status:** Initial Draft – To be reviewed and approved by all four team members.