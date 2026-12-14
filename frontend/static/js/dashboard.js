
/* =========================================
   1. DEMO FALLBACK DATA
========================================= */

const demoReports = [
    {
        id: 101,
        event: "Pothole",
        location: "Demo Road A",
        lat: 13.9299,
        lng: 75.5681,
        severity: "High",
        pdi: 78,
        confidence: 0.91,
        source: "Simulation",
        status: "Pending"
    },
    {
        id: 102,
        event: "Pothole",
        location: "Demo Road B",
        lat: 13.9350,
        lng: 75.5750,
        severity: "Medium",
        pdi: 48,
        confidence: 0.86,
        source: "Simulation",
        status: "Pending"
    },
    {
        id: 103,
        event: "Speed Breaker",
        location: "Demo Road C",
        lat: 13.9220,
        lng: 75.5600,
        severity: "Low",
        pdi: 22,
        confidence: 0.94,
        source: "Simulation",
        status: "Verified"
    },
    {
        id: 104,
        event: "Pothole",
        location: "Demo Road D",
        lat: 13.9400,
        lng: 75.5650,
        severity: "High",
        pdi: 85,
        confidence: 0.89,
        source: "Simulation",
        status: "Pending"
    },
    {
        id: 105,
        event: "Normal Road",
        location: "Demo Road E",
        lat: 13.9180,
        lng: 75.5800,
        severity: "Low",
        pdi: 5,
        confidence: 0.97,
        source: "Simulation",
        status: "Verified"
    }
];


/* =========================================
   2. DASHBOARD DATA
========================================= */

let dashboardReports = [];
let dashboardSummary = null;
let dashboardSeverity = null;

let dashboardClusters = [];
let dashboardNoiseReports = [];
let clusterParameters = {};

let usingDemoFallback = false;

let map;
let currentTileLayer;
let reportMarkers = [];

// Road photo gallery and independent map markers.
let dashboardRoadPhotos = [];
let roadPhotoMarkers = [];

let severityChartInstance = null;
let eventChartInstance = null;


/* =========================================
   3. API HELPER
========================================= */


async function fetchAPI(endpoint) {

    const response = await fetch(endpoint);

    if (response.status === 401) {

        window.location.replace("/login");

        const error = new Error("Employee login required.");
        error.status = 401;

        throw error;
    }

    if (!response.ok) {
        const error = new Error(`API request failed: ${response.status}`);
        error.status = response.status;
        throw error;
    }

    const result = await response.json();

    if (result.success === false) {
        throw new Error(result.message || "API error");
    }

    return result;
}



/* =========================================
   4. NORMALIZE REPORT DATA
========================================= */

function normalizeReport(report) {

    const eventNames = {
        pothole: "Pothole",
        speed_breaker: "Speed Breaker",
        normal: "Normal Road"
    };

    const severityNames = {
        low: "Low",
        medium: "Medium",
        high: "High"
    };

    const event = report.event_type
        ? eventNames[report.event_type] || report.event_type
        : report.event;

    const severity = report.severity_level
        ? severityNames[report.severity_level] || "Unassigned"
        : report.severity || "Unassigned";

    const status = report.verification_status
        ? report.verification_status.charAt(0).toUpperCase() +
          report.verification_status.slice(1)
        : report.status || "Pending";

    const latitude = report.latitude ?? report.lat;
    const longitude = report.longitude ?? report.lng;

    let location = report.location;

    if (
        !location &&
        Number.isFinite(Number(latitude)) &&
        Number.isFinite(Number(longitude))
    ) {
        location =
            `${Number(latitude).toFixed(4)}, ${Number(longitude).toFixed(4)}`;
    }

    return {
        id: report.report_id ?? report.id,
        event,
        location: location || "Location unavailable",
        lat: Number(latitude),
        lng: Number(longitude),
        severity,
        pdi: report.severity_score ?? report.pdi ?? null,
        confidence: Number(report.confidence ?? 0),
        source: report.source
            ? report.source.charAt(0).toUpperCase() +
              report.source.slice(1)
            : "Unknown",
        status
    };
}


/* =========================================
   5. LOAD DASHBOARD DATA
========================================= */

async function loadDashboardData() {

    try {

        const [
            reportsResult,
            summaryResult,
            severityResult,
            clustersResult
        ] = await Promise.all([
            fetchAPI("/api/reports"),
            fetchAPI("/api/analytics/summary"),
            fetchAPI("/api/analytics/severity"),
            fetchAPI("/api/clusters")
        ]);

        if (!Array.isArray(reportsResult.data)) {
            throw new Error("Invalid reports response.");
        }

        dashboardReports =
            reportsResult.data.map(normalizeReport);

        dashboardSummary = summaryResult.data;

        dashboardSeverity = severityResult.data;

        dashboardClusters =
            clustersResult.data.clusters || [];

        dashboardNoiseReports =
            clustersResult.data.noise_reports || [];

        clusterParameters =
            clustersResult.data.parameters || {};

        usingDemoFallback = false;

        console.log("Backend connected successfully.");
        console.log("Reports:", dashboardReports.length);
        console.log("DBSCAN clusters:", dashboardClusters);

    } catch (error) {

    console.error("Dashboard loading error:", error);

    if (error.status === 401) {
        return;
    }

    console.warn("Using demo fallback data.");

        dashboardReports =
            demoReports.map(report => ({ ...report }));

        usingDemoFallback = true;

        dashboardSummary =
            calculateSummaryFromReports(dashboardReports);

        dashboardSeverity = {
            total_reports: dashboardReports.length,
            severity_distribution:
                calculateSeverityCounts(dashboardReports)
        };

        dashboardClusters = [];
        dashboardNoiseReports = [];
        clusterParameters = {};
    }

    updateStatistics();
    displayReports();
    renderMapMarkers();
    renderClusters();
    createCharts();
}


/* =========================================
   6. FALLBACK ANALYTICS
========================================= */

function calculateSummaryFromReports(reports) {

    const eventCounts = {
        normal: 0,
        pothole: 0,
        speed_breaker: 0
    };

    const sourceCounts = {
        live: 0,
        simulation: 0
    };

    reports.forEach(report => {

        if (report.event === "Pothole") {
            eventCounts.pothole++;
        } else if (report.event === "Speed Breaker") {
            eventCounts.speed_breaker++;
        } else if (report.event === "Normal Road") {
            eventCounts.normal++;
        }

        const source = report.source.toLowerCase();

        if (source === "live" || source === "simulation") {
            sourceCounts[source]++;
        }
    });

    return {
        total_reports: reports.length,
        event_counts: eventCounts,
        source_counts: sourceCounts
    };
}


function calculateSeverityCounts(reports) {

    const counts = {
        low: 0,
        medium: 0,
        high: 0,
        unassigned: 0
    };

    reports.forEach(report => {

        const severity = report.severity.toLowerCase();

        if (Object.prototype.hasOwnProperty.call(counts, severity)) {
            counts[severity]++;
        } else {
            counts.unassigned++;
        }
    });

    return counts;
}


/* =========================================
   7. DASHBOARD STATISTICS
========================================= */

function updateStatistics() {

    const eventCounts = dashboardSummary.event_counts;

    const severityCounts =
        dashboardSeverity.severity_distribution;

    document.getElementById("totalReports").textContent =
        dashboardSummary.total_reports ?? dashboardReports.length;

    document.getElementById("totalPotholes").textContent =
        eventCounts.pothole ?? 0;

    document.getElementById("highSeverity").textContent =
        severityCounts.high ?? 0;

    document.getElementById("totalClusters").textContent =
        usingDemoFallback ? "—" : dashboardClusters.length;
}


/* =========================================
   8. REPORT TABLE
========================================= */

function displayReports() {

    const tableBody =
        document.getElementById("reportsTableBody");

    if (!tableBody) return;

    tableBody.innerHTML = "";

    if (dashboardReports.length === 0) {

        const row = document.createElement("tr");
        const cell = document.createElement("td");

        cell.colSpan = 7;
        cell.textContent = "No reports available.";
        cell.style.textAlign = "center";

        row.appendChild(cell);
        tableBody.appendChild(row);

        return;
    }

    dashboardReports.forEach(report => {

        const row = document.createElement("tr");

        const severityClass =
            String(report.severity || "unassigned").toLowerCase();

        const hasPdi =
            report.pdi !== null &&
            report.pdi !== undefined &&
            report.pdi !== "" &&
            Number.isFinite(Number(report.pdi));

        const pdiValue = hasPdi
            ? Number(report.pdi).toFixed(2)
            : "—";

        const values = [
            `#${report.id}`,
            report.event,
            report.location,
            pdiValue,
            report.severity || "Unassigned",
            report.source,
            report.status
        ];

        values.forEach((value, index) => {

            const cell = document.createElement("td");

            if (index === 3 && hasPdi) {

                cell.textContent = value;
                cell.style.fontWeight = "600";

            } else if (
                index === 4 &&
                report.severity !== "Unassigned"
            ) {

                const badge = document.createElement("span");

                badge.className =
                    `severity-badge ${severityClass}`;

                badge.textContent = value;

                cell.appendChild(badge);

            } else {

                cell.textContent = value;
            }

            row.appendChild(cell);
        });

        tableBody.appendChild(row);
    });
}


/* =========================================
   9. DBSCAN CLUSTER DISPLAY
========================================= */

function renderClusters() {

    const container =
        document.getElementById("clusterContent");

    if (!container) return;

    container.innerHTML = "";

    if (usingDemoFallback) {

        container.textContent =
            "Cluster information is unavailable while using demo fallback data.";

        return;
    }

    if (dashboardClusters.length === 0) {

        container.textContent =
            "No pothole clusters detected yet.";

        return;
    }

    const heading = document.createElement("div");

    heading.className = "cluster-summary";

    heading.innerHTML = `
        <h3>DBSCAN Analysis Results</h3>
        <p>
            ${dashboardClusters.length} cluster(s) detected from
            ${dashboardReports.length} reports.
        </p>
        <p>
            Distance threshold:
            ${Number(clusterParameters.distance_threshold_meters || 0)}
            metres
        </p>
        <p>
            Minimum reports per cluster:
            ${Number(clusterParameters.minimum_reports || 0)}
        </p>
    `;

    container.appendChild(heading);

    dashboardClusters.forEach(cluster => {

        const card = document.createElement("div");

        card.className = "cluster-card";

        const reportIds =
            Array.isArray(cluster.report_ids)
                ? cluster.report_ids
                : [];

        const reportCount =
            Number(cluster.report_count || reportIds.length);

        const reportList = reportIds.length
            ? reportIds.map(id => `#${id}`).join(", ")
            : "No report IDs available";

        card.innerHTML = `
            <div class="cluster-card-header">
                <h3>Cluster #${escapeHTML(cluster.cluster_id)}</h3>
                <span class="cluster-count">
                    ${reportCount} reports
                </span>
            </div>

            <div class="cluster-details">
                <p>
                    <strong>Centre latitude:</strong>
                    ${escapeHTML(cluster.center_latitude)}
                </p>

                <p>
                    <strong>Centre longitude:</strong>
                    ${escapeHTML(cluster.center_longitude)}
                </p>

                <p>
                    <strong>Grouped reports:</strong>
                    ${escapeHTML(reportList)}
                </p>
            </div>
        `;

        container.appendChild(card);
    });

    const noiseSection = document.createElement("div");

    noiseSection.className = "noise-section";

    const noiseHeading = document.createElement("h3");

    noiseHeading.textContent =
        `Unclustered Reports (Noise): ${dashboardNoiseReports.length}`;

    noiseSection.appendChild(noiseHeading);

    if (dashboardNoiseReports.length === 0) {

        const message = document.createElement("p");

        message.textContent =
            "No noise reports. All eligible reports belong to a cluster.";

        noiseSection.appendChild(message);

    } else {

        const list = document.createElement("ul");

        dashboardNoiseReports.forEach(report => {

            const item = document.createElement("li");

            item.textContent =
                `Report #${report.report_id} — ` +
                `${report.latitude}, ${report.longitude}`;

            list.appendChild(item);
        });

        noiseSection.appendChild(list);
    }

    container.appendChild(noiseSection);
}


/* =========================================
   10. MAP INITIALIZATION
========================================= */

const streetLayer = L.tileLayer(
    "https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png",
    {
        attribution:
            '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
        maxZoom: 19
    }
);

const satelliteLayer = L.tileLayer(
    "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
    {
        attribution:
            "Tiles &copy; Esri — Source: Esri, Maxar, Earthstar Geographics, and the GIS User Community",
        maxZoom: 19
    }
);


function initializeMap() {

    const mapElement = document.getElementById("map");

    if (!mapElement || typeof L === "undefined") {

        console.error("Leaflet could not be loaded.");

        return;
    }

    map = L.map("map").setView([13.9299, 75.5681], 14);

    currentTileLayer = streetLayer;

    currentTileLayer.addTo(map);
}


/* =========================================
   11. HTML ESCAPING
========================================= */

function escapeHTML(value) {

    return String(value).replace(/[&<>"']/g, character => {

        const replacements = {
            "&": "&amp;",
            "<": "&lt;",
            ">": "&gt;",
            '"': "&quot;",
            "'": "&#039;"
        };

        return replacements[character];
    });
}


/* =========================================
   12. GROUPED MAP MARKERS
========================================= */

function renderMapMarkers() {

    if (!map) return;

    reportMarkers.forEach(marker => map.removeLayer(marker));

    reportMarkers = [];

    const severityColors = {
        Low: "#35A56B",
        Medium: "#E9A23B",
        High: "#D9534F",
        Unassigned: "#7A8580"
    };

    const groupedReports = new Map();

    dashboardReports.forEach(report => {

        if (
            !Number.isFinite(report.lat) ||
            !Number.isFinite(report.lng)
        ) {
            return;
        }

        const key =
            `${report.lat.toFixed(6)},${report.lng.toFixed(6)}`;

        if (!groupedReports.has(key)) {
            groupedReports.set(key, []);
        }

        groupedReports.get(key).push(report);
    });

    groupedReports.forEach(reports => {

        const firstReport = reports[0];

        const count = reports.length;

        const markerColor =
            severityColors[firstReport.severity] || "#7A8580";

        const marker = L.marker(
            [firstReport.lat, firstReport.lng],
            {
                icon: L.divIcon({

                    className: "roadwatch-group-marker",

                    html: `
                        <div style="
                            width: 34px;
                            height: 34px;
                            border-radius: 50%;
                            background: ${markerColor};
                            border: 3px solid white;
                            box-shadow: 0 2px 7px rgba(0,0,0,0.35);
                            display: flex;
                            align-items: center;
                            justify-content: center;
                            color: white;
                            font-size: 13px;
                            font-weight: bold;
                        ">
                            ${count}
                        </div>
                    `,

                    iconSize: [34, 34],
                    iconAnchor: [17, 17],
                    popupAnchor: [0, -17]
                })
            }
        );

        const popupContent = `
            <div style="min-width: 190px;">

                <strong>
                    ${count} report${count > 1 ? "s" : ""} at this location
                </strong>

                <hr>

                ${reports.map(report => `

                    <div style="margin-bottom: 10px;">

                        <strong>
                            Report #${escapeHTML(report.id)}
                        </strong>

                        <p>
                            Type: ${escapeHTML(report.event)}
                        </p>

                        <p>
                            Severity: ${escapeHTML(report.severity)}
                        </p>

                        <p>
                            PDI: ${
                                report.pdi !== null
                                    ? `${escapeHTML(report.pdi)}/100`
                                    : "Not assigned"
                            }
                        </p>

                        <p>
                            Confidence:
                            ${(report.confidence * 100).toFixed(0)}%
                        </p>

                        <p>
                            Source: ${escapeHTML(report.source)}
                        </p>

                    </div>

                    <hr>

                `).join("")}

            </div>
        `;

        marker.bindPopup(popupContent);

        marker.addTo(map);

        reportMarkers.push(marker);
    });

    if (reportMarkers.length > 0) {

        const bounds =
            L.featureGroup(reportMarkers).getBounds();

        if (bounds.isValid()) {

            map.fitBounds(
                bounds,
                { padding: [35, 35] }
            );
        }
    }
}


/* =========================================
   ROAD PHOTOS: GALLERY AND MAP MARKERS
========================================= */

function getPhotoSeverityColor(photo) {

    if (!photo.report_id || !photo.severity_level) {
        return "#35A56B";
    }

    const severity = String(photo.severity_level).toLowerCase();

    if (severity === "low") return "#35A56B";
    if (severity === "medium") return "#E9A23B";
    if (severity === "high" || severity === "critical") {
        return "#D9534F";
    }

    return "#35A56B";
}


function formatPhotoDate(value) {

    if (!value) return "Not available";

    const date = new Date(value);

    if (Number.isNaN(date.getTime())) {
        return escapeHTML(value);
    }

    return escapeHTML(date.toLocaleString());
}


function getPhotoLocationDescription(photo) {

    if (photo.location_source === "exif_capture") {
        return "Photo capture location (EXIF-reported)";
    }

    if (photo.location_source === "device_upload") {
        return "Phone location at upload time";
    }

    return "Location unavailable";
}


function getPhotoTimeDescription(photo) {

    if (photo.captured_at) {
        return `EXIF-reported capture time: ${formatPhotoDate(photo.captured_at)}`;
    }

    return `Server upload time: ${formatPhotoDate(photo.uploaded_at)}`;
}


function renderRoadPhotoGallery() {

    const gallery = document.getElementById("roadPhotoGallery");
    const countElement = document.getElementById("photoGalleryCount");

    if (!gallery) return;

    if (countElement) {
        countElement.textContent =
            `${dashboardRoadPhotos.length} photo(s)`;
    }

    if (dashboardRoadPhotos.length === 0) {

        gallery.innerHTML = `
            <div class="photo-gallery-message">
                <strong>No road photos found.</strong>
                <p>
                    Photos submitted from the mobile page will
                    appear here.
                </p>
            </div>
        `;

        return;
    }

    gallery.innerHTML = dashboardRoadPhotos.map(photo => {

        const status = String(
            photo.screening_status || "pending"
        ).toLowerCase();

        const allowedStatuses = ["pending", "approved", "rejected"];

        const safeStatus = allowedStatuses.includes(status)
            ? status
            : "pending";

        const statusLabel =
            safeStatus.charAt(0).toUpperCase() + safeStatus.slice(1);

        const hasCoordinates =
            photo.map_latitude !== null &&
            photo.map_latitude !== undefined &&
            photo.map_longitude !== null &&
            photo.map_longitude !== undefined &&
            Number.isFinite(Number(photo.map_latitude)) &&
            Number.isFinite(Number(photo.map_longitude));

        const locationText = hasCoordinates
            ? `${Number(photo.map_latitude).toFixed(6)}, ${Number(photo.map_longitude).toFixed(6)}`
            : "GPS location unavailable";

        const severityText = photo.report_id
            ? `Linked report #${escapeHTML(photo.report_id)} — ${escapeHTML(photo.severity_level || "Severity unavailable")}`
            : "Photo observation — severity not assessed";

        const screeningText = photo.screening_reason
            ? escapeHTML(photo.screening_reason)
            : "No screening explanation available.";

        return `
            <article class="road-photo-card">

                <img
                    class="road-photo-thumbnail"
                    src="${escapeHTML(photo.image_url)}"
                    alt="Road observation photo ${escapeHTML(photo.photo_id)}"
                    loading="lazy"
                >

                <div class="road-photo-card-body">

                    <div class="road-photo-card-heading">

                        <h3>
                            Photo #${escapeHTML(photo.photo_id)}
                        </h3>

                        <span class="photo-status-badge photo-status-${safeStatus}">
                            ${statusLabel}
                        </span>

                    </div>

                    <div class="road-photo-details">

                        <div class="road-photo-detail">
                            <i data-lucide="map-pin"></i>
                            <span>${escapeHTML(locationText)}</span>
                        </div>

                        <div class="road-photo-detail">
                            <i data-lucide="navigation"></i>
                            <span>${escapeHTML(getPhotoLocationDescription(photo))}</span>
                        </div>

                        <div class="road-photo-detail">
                            <i data-lucide="clock"></i>
                            <span>${getPhotoTimeDescription(photo)}</span>
                        </div>

                        <div class="road-photo-detail">
                            <i data-lucide="upload"></i>
                            <span>
                                Uploaded: ${formatPhotoDate(photo.uploaded_at)}
                            </span>
                        </div>

                        ${
                            photo.upload_gps_accuracy !== null &&
                            photo.upload_gps_accuracy !== undefined
                                ? `
                                    <div class="road-photo-detail">
                                        <i data-lucide="crosshair"></i>
                                        <span>
                                            Upload GPS accuracy:
                                            ±${escapeHTML(photo.upload_gps_accuracy)} m
                                        </span>
                                    </div>
                                `
                                : ""
                        }

                    </div>

                    <div class="road-photo-severity">
                        <strong>${severityText}</strong>
                        <p>
                            Road-content screening:
                            ${escapeHTML(photo.road_content_status || "Not run")}
                        </p>
                        <p>
                            AI-image screening:
                            ${escapeHTML(photo.ai_detection_status || "Not run")}
                        </p>
                        <p>${screeningText}</p>
                    </div>

                    <div class="road-photo-card-actions">

                        ${
                            hasCoordinates
                                ? `
                                    <button
                                        type="button"
                                        class="locate-photo-button"
                                        data-photo-id="${escapeHTML(photo.photo_id)}"
                                    >
                                        Locate on map
                                    </button>
                                `
                                : `
                                    <button type="button" disabled>
                                        No GPS location
                                    </button>
                                `
                        }

                        <button
                            type="button"
                            data-photo-open="${escapeHTML(photo.photo_id)}"
                        >
                            Open photo
                        </button>

                        <button
                            type="button"
                            class="delete-photo-button"
                            data-photo-delete="${escapeHTML(photo.photo_id)}"
                        >
                            <i data-lucide="trash-2"></i>
                            Delete photo
                        </button>

                    </div>

                </div>

            </article>
        `;

    }).join("");

    if (typeof lucide !== "undefined") {
        lucide.createIcons();
    }
}


function renderRoadPhotoMarkers() {

    if (!map) return;

    roadPhotoMarkers.forEach(marker => {
        map.removeLayer(marker);
    });

    roadPhotoMarkers = [];

    dashboardRoadPhotos.forEach(photo => {

        if (
            photo.map_latitude === null ||
            photo.map_latitude === undefined ||
            photo.map_longitude === null ||
            photo.map_longitude === undefined
        ) {
            return;
        }

        const latitude = Number(photo.map_latitude);
        const longitude = Number(photo.map_longitude);

        if (
            !Number.isFinite(latitude) ||
            !Number.isFinite(longitude) ||
            latitude < -90 ||
            latitude > 90 ||
            longitude < -180 ||
            longitude > 180
        ) {
            return;
        }

        const markerColor = getPhotoSeverityColor(photo);

        const severityText = photo.report_id
            ? escapeHTML(photo.severity_level || "Severity unavailable")
            : "Not assessed";

        const locationDescription =
            escapeHTML(getPhotoLocationDescription(photo));

        const timeDescription =
            photo.captured_at
                ? `Capture time (EXIF-reported): ${formatPhotoDate(photo.captured_at)}`
                : `Upload time: ${formatPhotoDate(photo.uploaded_at)}`;

        const gpsAccuracy =
            photo.upload_gps_accuracy !== null &&
            photo.upload_gps_accuracy !== undefined
                ? `Upload GPS accuracy: ±${escapeHTML(photo.upload_gps_accuracy)} m`
                : "GPS accuracy unavailable";

        const marker = L.marker(
            [latitude, longitude],
            {
                icon: L.divIcon({

                    className: "road-photo-map-marker",

                    html: `
                        <div style="
                            width: 31px;
                            height: 31px;
                            border-radius: 50%;
                            background: ${markerColor};
                            border: 3px solid white;
                            box-shadow: 0 2px 7px rgba(0,0,0,0.35);
                            display: flex;
                            align-items: center;
                            justify-content: center;
                            color: white;
                            font-size: 15px;
                            font-weight: bold;
                        ">
                            📷
                        </div>
                    `,

                    iconSize: [31, 31],
                    iconAnchor: [15, 15],
                    popupAnchor: [0, -16]
                })
            }
        );

        const popupContent = `
            <div style="width: 220px; max-width: 100%;">

                <strong>
                    Road Photo #${escapeHTML(photo.photo_id)}
                </strong>

                <img
                    src="${escapeHTML(photo.image_url)}"
                    alt="Road observation"
                    style="
                        display: block;
                        width: 100%;
                        max-height: 145px;
                        object-fit: cover;
                        margin: 9px 0;
                        border-radius: 7px;
                    "
                >

                <p>
                    <strong>Review:</strong>
                    ${escapeHTML(photo.screening_status || "pending")}
                </p>

                <p>
                    <strong>Severity:</strong>
                    ${severityText}
                </p>

                <p>${locationDescription}</p>

                <p>
                    GPS: ${latitude.toFixed(6)}, ${longitude.toFixed(6)}
                </p>

                <p>${gpsAccuracy}</p>

                <p>${timeDescription}</p>

                <p>
                    <strong>Screening:</strong>
                    ${escapeHTML(photo.road_content_status || "Not run")}
                </p>

                <a
                    href="${escapeHTML(photo.image_url)}"
                    target="_blank"
                    rel="noopener noreferrer"
                >
                    Open full photo
                </a>

            </div>
        `;

        marker.bindPopup(popupContent);

        marker.addTo(map);

        roadPhotoMarkers.push({
            photoId: String(photo.photo_id),
            marker: marker
        });
    });
}


async function loadRoadPhotos() {

    const gallery = document.getElementById("roadPhotoGallery");
    const filter = document.getElementById("photoStatusFilter");

    if (!gallery) return;

    const selectedStatus = filter ? filter.value : "all";

    gallery.innerHTML = `
        <div class="photo-gallery-message">
            Loading road photographs...
        </div>
    `;

    try {

        const result = await fetchAPI(
            `/api/road-photos?status=${encodeURIComponent(selectedStatus)}`
        );

        dashboardRoadPhotos = Array.isArray(result.photos)
            ? result.photos
            : [];

        renderRoadPhotoGallery();
        renderRoadPhotoMarkers();

    } catch (error) {

        console.error("Road photo loading failed:", error);

        gallery.innerHTML = `
            <div class="photo-gallery-message">
                <strong>Could not load road photos.</strong>
                <p>${escapeHTML(error.message)}</p>
            </div>
        `;

        const countElement =
            document.getElementById("photoGalleryCount");

        if (countElement) {
            countElement.textContent = "Loading failed";
        }
    }
}


function locateRoadPhoto(photoId) {

    const photoMarker = roadPhotoMarkers.find(item =>
        item.photoId === String(photoId)
    );

    if (!photoMarker || !map) {

        alert("This photo does not have an available map location.");

        return;
    }

    showDashboardSection("monitoring-map");

    setTimeout(() => {

        map.invalidateSize();

        map.setView(
            photoMarker.marker.getLatLng(),
            17,
            { animate: true }
        );

        photoMarker.marker.openPopup();

    }, 200);
}


async function deleteRoadPhoto(photoId) {

    const confirmed = window.confirm(
        `Are you sure you want to permanently delete Photo #${photoId}?\n\nThis will remove the photo and its database record. This action cannot be undone.`
    );

    if (!confirmed) return;

    try {

        const response = await fetch(
            `/api/road-photos/${encodeURIComponent(photoId)}`,
            {
                method: "DELETE",
                credentials: "same-origin"
            }
        );

        const result = await response.json();

        if (response.status === 401) {
            window.location.replace("/login");
            return;
        }

        if (!response.ok || result.success === false) {
            throw new Error(
                result.message || "Could not delete the photo."
            );
        }

        alert(result.message || "Photo deleted successfully!");

        // Refresh gallery and map markers.
        await loadRoadPhotos();

    } catch (error) {

        console.error("Photo deletion failed:", error);

        alert(
            "Could not delete the photo: " + error.message
        );
    }
}



function setupRoadPhotoGallery() {

    const filter = document.getElementById("photoStatusFilter");
    const refreshButton = document.getElementById("refreshRoadPhotos");
    const gallery = document.getElementById("roadPhotoGallery");

    if (filter) {

        filter.addEventListener("change", function () {
            loadRoadPhotos();
        });
    }

    if (refreshButton) {

        refreshButton.addEventListener("click", async function () {

            refreshButton.disabled = true;

            try {
                await loadRoadPhotos();
            } finally {
                refreshButton.disabled = false;
            }
        });
    }

    if (gallery) {

        gallery.addEventListener("click", function (event) {
                        const deleteButton =
                event.target.closest("[data-photo-delete]");

            if (deleteButton) {
                deleteRoadPhoto(
                    deleteButton.dataset.photoDelete
                );
                return;
            }

            const locateButton =
                event.target.closest("[data-photo-id]");

            if (locateButton) {

                locateRoadPhoto(locateButton.dataset.photoId);

                return;
            }

            const openButton =
                event.target.closest("[data-photo-open]");

            if (openButton) {

                const photo = dashboardRoadPhotos.find(item =>
                    String(item.photo_id) ===
                    String(openButton.dataset.photoOpen)
                );

                if (photo && photo.image_url) {
                    window.open(
                        photo.image_url,
                        "_blank",
                        "noopener,noreferrer"
                    );
                }
            }
        });
    }
}



/* =========================================
   13. STREET / SATELLITE SWITCHING
========================================= */

function setupMapLayerSelector() {

    const selector = document.getElementById("mapLayer");

    if (!selector || !map) return;

    selector.addEventListener("change", function () {

        map.removeLayer(currentTileLayer);

        if (this.value === "satellite") {
            currentTileLayer = satelliteLayer;
        } else {
            currentTileLayer = streetLayer;
        }

        currentTileLayer.addTo(map);
    });
}


/* =========================================
   14. ANALYTICS CHARTS
========================================= */

function createCharts() {

    if (typeof Chart === "undefined") {

        console.error("Chart.js could not be loaded.");

        return;
    }

    const severityCounts =
        dashboardSeverity.severity_distribution;

    const eventCounts =
        dashboardSummary.event_counts;

    const severityCanvas =
        document.getElementById("severityChart");

    const eventCanvas =
        document.getElementById("eventChart");

    if (severityCanvas) {

        if (severityChartInstance) {
            severityChartInstance.destroy();
        }

        severityChartInstance = new Chart(severityCanvas, {

            type: "doughnut",

            data: {

                labels: [
                    "Low",
                    "Medium",
                    "High",
                    "Unassigned"
                ],

                datasets: [{

                    data: [
                        severityCounts.low ?? 0,
                        severityCounts.medium ?? 0,
                        severityCounts.high ?? 0,
                        severityCounts.unassigned ?? 0
                    ],

                    backgroundColor: [
                        "#35A56B",
                        "#E9A23B",
                        "#D9534F",
                        "#7A8580"
                    ],

                    borderWidth: 0
                }]
            },

            options: {

                responsive: true,
                maintainAspectRatio: true,

                plugins: {
                    legend: {
                        position: "bottom"
                    }
                }
            }
        });
    }

    if (eventCanvas) {

        if (eventChartInstance) {
            eventChartInstance.destroy();
        }

        eventChartInstance = new Chart(eventCanvas, {

            type: "bar",

            data: {

                labels: [
                    "Pothole",
                    "Speed Breaker",
                    "Normal Road"
                ],

                datasets: [{

                    label: "Number of reports",

                    data: [
                        eventCounts.pothole ?? 0,
                        eventCounts.speed_breaker ?? 0,
                        eventCounts.normal ?? 0
                    ],

                    backgroundColor: "#26734D",
                    borderRadius: 5
                }]
            },

            options: {

                responsive: true,
                maintainAspectRatio: true,

                scales: {
                    y: {
                        beginAtZero: true,
                        ticks: {
                            precision: 0
                        }
                    }
                },

                plugins: {
                    legend: {
                        display: false
                    }
                }
            }
        });
    }
}


/* =========================================
   15. CSV EXPORT
========================================= */

function exportReports() {

    window.location.href = "/api/reports/export";
}


/* =========================================
   16. BUTTON EVENTS
========================================= */

function setupButtons() {

    const exportButton =
        document.getElementById("exportCsv");

    if (exportButton) {
        exportButton.addEventListener("click", exportReports);
    }

    const viewAllButton =
        document.getElementById("viewAllReports");

    if (viewAllButton) {

        viewAllButton.addEventListener("click", function () {

            const reportsSection =
                document.getElementById("reports");

            if (reportsSection) {

                reportsSection.scrollIntoView({
                    behavior: "smooth"
                });
            }
        });
    }
}


/* =========================================
   17. DATA INTEGRITY SUMMARY
========================================= */

async function loadIntegritySummary() {

    const status =
        document.getElementById("integrityStatus");

    const fields = {
        total: document.getElementById("integrityTotal"),
        signed: document.getElementById("integritySigned"),
        verified: document.getElementById("integrityVerified"),
        tampered: document.getElementById("integrityTampered"),
        pending: document.getElementById("integrityPending")
    };

    try {

        if (status) {
            status.textContent = "Checking report integrity...";
        }

        const result =
            await fetchAPI("/api/integrity/summary");

        const data = result.data;

        if (!data) {
            throw new Error("Invalid integrity summary response.");
        }

        fields.total.textContent = data.total_reports ?? 0;
        fields.signed.textContent = data.signed_reports ?? 0;
        fields.verified.textContent = data.verified_reports ?? 0;
        fields.tampered.textContent = data.tampered_reports ?? 0;
        fields.pending.textContent = data.pending_reports ?? 0;

        if (status) {

            if (data.tampered_reports > 0) {

                status.textContent =
                    `WARNING: ${data.tampered_reports} report(s) failed integrity verification.`;

            } else if (data.pending_reports > 0) {

                status.textContent =
                    `Integrity check completed. ${data.verified_reports} report(s) verified successfully. ${data.pending_reports} report(s) are pending verification.`;

            } else {

                status.textContent =
                    `Integrity check completed. All ${data.verified_reports} signed report(s) passed verification.`;
            }
        }

        console.log("Data integrity summary:", data);

    } catch (error) {

        console.error("Integrity summary loading error:", error);

        Object.values(fields).forEach(field => {

            if (field) {
                field.textContent = "—";
            }
        });

        if (status) {
            status.textContent =
                "Unable to load integrity information. Please try refreshing.";
        }
    }
}


/* =========================================
   18. DATA INTEGRITY REFRESH BUTTON
========================================= */

function setupIntegrityRefresh() {

    const refreshButton =
        document.getElementById("refreshIntegrity");

    if (!refreshButton) return;

    refreshButton.addEventListener("click", async function () {

        refreshButton.disabled = true;

        try {
            await loadIntegritySummary();
        } finally {
            refreshButton.disabled = false;
        }
    });
}


/* =========================================
   19. ANDROID SENSOR DATA
========================================= */

async function loadSensorReadings() {

    const tableBody =
        document.getElementById("sensorTableBody");

    const status =
        document.getElementById("sensorStatus");

    if (!tableBody) return;

    try {

        if (status) {
            status.textContent = "Loading sensor readings...";
        }

        const result =
            await fetchAPI("/api/sensor-readings");

        const readings = Array.isArray(result.data)
            ? result.data
            : [];

        const total = readings.length;

        const validAcceleration = readings.filter(
            reading =>
                reading.acceleration_magnitude !== null &&
                reading.acceleration_magnitude !== undefined
        ).length;

        const validGyroscope = readings.filter(
            reading =>
                reading.gyroscope_magnitude !== null &&
                reading.gyroscope_magnitude !== undefined
        ).length;

        const validGPS = readings.filter(
            reading =>
                reading.latitude !== null &&
                reading.latitude !== undefined &&
                reading.longitude !== null &&
                reading.longitude !== undefined
        ).length;

        document.getElementById("sensorTotal").textContent = total;

        document.getElementById("sensorAcceleration").textContent =
            validAcceleration;

        document.getElementById("sensorGyroscope").textContent =
            validGyroscope;

        document.getElementById("sensorGPS").textContent =
            validGPS;

        tableBody.innerHTML = "";

        if (readings.length === 0) {

            const row = document.createElement("tr");
            const cell = document.createElement("td");

            cell.colSpan = 8;
            cell.textContent = "No mobile sensor readings available.";
            cell.style.textAlign = "center";

            row.appendChild(cell);
            tableBody.appendChild(row);

            if (status) {
                status.textContent = "No sensor readings found.";
            }

            return;
        }

        function formatValue(value, decimals = 3) {

            if (
                value === null ||
                value === undefined ||
                value === ""
            ) {
                return "—";
            }

            const number = Number(value);

            return Number.isFinite(number)
                ? number.toFixed(decimals)
                : "—";
        }

        readings.slice(0, 20).forEach(reading => {

            const row = document.createElement("tr");

            const timestamp = reading.timestamp
                ? new Date(reading.timestamp).toLocaleString()
                : "—";

            const coordinates =
                reading.latitude !== null &&
                reading.latitude !== undefined &&
                reading.longitude !== null &&
                reading.longitude !== undefined
                    ? `${formatValue(reading.latitude, 5)}, ${formatValue(reading.longitude, 5)}`
                    : "GPS unavailable";

            const values = [
                `#${reading.reading_id ?? "—"}`,
                reading.device_id ?? "—",
                timestamp,
                formatValue(reading.acceleration_magnitude),
                formatValue(reading.peak_acceleration),
                formatValue(reading.gyroscope_magnitude),
                coordinates,
                reading.activity_context ?? "—"
            ];

            values.forEach(value => {

                const cell = document.createElement("td");

                cell.textContent = value;

                row.appendChild(cell);
            });

            tableBody.appendChild(row);
        });

        if (status) {

            status.textContent =
                `Showing ${Math.min(readings.length, 20)} of ${total} returned readings. ` +
                "Data is retrieved from the backend database.";
        }

        console.log("Sensor readings loaded:", total);

    } catch (error) {

        console.error("Sensor data loading error:", error);

        tableBody.innerHTML = "";

        const row = document.createElement("tr");
        const cell = document.createElement("td");

        cell.colSpan = 8;

        cell.textContent =
            "Unable to load sensor readings. Please try refreshing.";

        cell.style.textAlign = "center";

        row.appendChild(cell);
        tableBody.appendChild(row);

        if (status) {
            status.textContent = "Sensor API connection failed.";
        }

        document.getElementById("sensorTotal").textContent = "—";

        document.getElementById("sensorAcceleration").textContent = "—";

        document.getElementById("sensorGyroscope").textContent = "—";

        document.getElementById("sensorGPS").textContent = "—";
    }
}


/* =========================================
   20. SENSOR REFRESH BUTTON
========================================= */

function setupSensorRefresh() {

    const refreshButton =
        document.getElementById("refreshSensorData");

    if (!refreshButton) return;

    refreshButton.addEventListener("click", async function () {

        refreshButton.disabled = true;

        try {
            await loadSensorReadings();
        } finally {
            refreshButton.disabled = false;
        }
    });
}


/* =========================================
   21. START DASHBOARD
========================================= */

document.addEventListener("DOMContentLoaded", async function () {

    initializeMap();

    setupMapLayerSelector();

        setupButtons();

    setupSensorRefresh();

    setupIntegrityRefresh();

    // Set up and load road photos independently.
    setupRoadPhotoGallery();
    loadRoadPhotos();

    await loadDashboardData();

    // Load report integrity information.
    await loadIntegritySummary();

    // Sensor data loads independently from report data.
    await loadSensorReadings();

    console.log(
        usingDemoFallback
            ? "RoadWatch is displaying fallback demo data."
            : "RoadWatch dashboard initialized with backend and DBSCAN data."
    );
});


/* =========================================
   17. SIDEBAR PAGE NAVIGATION
========================================= */


function showDashboardSection(sectionId) {

    // Remember which sidebar item was clicked.
    const requestedSectionId = sectionId;

    // The map is now displayed inside the Overview section.
    if (sectionId === "monitoring-map") {
        sectionId = "overview";
    }

    const sections = document.querySelectorAll(".dashboard-section");
    const navLinks = document.querySelectorAll(".nav-link");

    const selectedSection = document.getElementById(sectionId);

    // Fall back to Overview if the requested section doesn't exist.
    if (!selectedSection) {
        sectionId = "overview";
    }

    // Hide all sections and show only the selected one.
    sections.forEach(section => {
        section.classList.toggle("active", section.id === sectionId);
    });

    // Highlight the sidebar item that was clicked.
    navLinks.forEach(link => {
        const linkSection = link.getAttribute("href").substring(1);

        link.classList.toggle(
            "active",
            linkSection === requestedSectionId
        );
    });

    // Start the main content at the top.
    const mainContent = document.querySelector(".main-content");

    if (mainContent) {
        mainContent.scrollTop = 0;
    }

    // Refresh map dimensions when Overview becomes visible.
    if (sectionId === "overview") {
        setTimeout(() => {
            if (typeof map !== "undefined" && map) {
                map.invalidateSize();
            }
        }, 150);
    }

    // Refresh responsive charts and layout.
    window.dispatchEvent(new Event("resize"));
}


function setupSidebarNavigation() {

    const navLinks = document.querySelectorAll(".nav-link");

    navLinks.forEach(link => {

        link.addEventListener("click", function (event) {

            event.preventDefault();

            const sectionId = this.getAttribute("href").substring(1);

            showDashboardSection(sectionId);

            // Update the browser URL without reloading the page.
            history.pushState(null, "", "#" + sectionId);
        });
    });

    // Support browser back and forward buttons.
    window.addEventListener("popstate", function () {

        const sectionId = window.location.hash.substring(1) || "overview";

        showDashboardSection(sectionId);
    });

    // Open the requested section when the dashboard first loads.
    const initialSection = window.location.hash.substring(1) || "monitoring-map";

    showDashboardSection(initialSection);
}

// Set up navigation after the HTML has loaded.
document.addEventListener("DOMContentLoaded", function () {

    setupSidebarNavigation();

});
