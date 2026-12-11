
/* =========================================
   1. DEMO FALLBACK DATA
   Used only when Flask backend is unavailable.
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

let usingDemoFallback = false;

let map;
let currentTileLayer;
let reportMarkers = [];

let severityChartInstance = null;
let eventChartInstance = null;


/* =========================================
   3. API HELPERS
========================================= */

async function fetchAPI(endpoint) {

    const response = await fetch(endpoint);

    if (!response.ok) {
        throw new Error(
            `API request failed: ${response.status} ${response.statusText}`
        );
    }

    const result = await response.json();

    if (result.success === false) {
        throw new Error(result.message || "API returned an error.");
    }

    return result;
}


/* =========================================
   4. CONVERT BACKEND REPORTS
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
   5. LOAD BACKEND DATA
========================================= */

async function loadDashboardData() {

    try {

        const [
            reportsResult,
            summaryResult,
            severityResult
        ] = await Promise.all([

            fetchAPI("/api/reports"),

            fetchAPI("/api/analytics/summary"),

            fetchAPI("/api/analytics/severity")

        ]);

        if (!Array.isArray(reportsResult.data)) {
            throw new Error("Invalid reports response from backend.");
        }

        dashboardReports = reportsResult.data.map(normalizeReport);

        dashboardSummary = summaryResult.data;

        dashboardSeverity = severityResult.data;

        usingDemoFallback = false;

        console.log("RoadWatch connected to Flask backend.");

        console.log("Reports loaded:", dashboardReports.length);

    } catch (error) {

        console.error("Could not load backend data:", error);

        console.warn(
            "Displaying the five simulated demo reports as fallback data."
        );

        dashboardReports = demoReports.map(report => ({ ...report }));

        usingDemoFallback = true;

        dashboardSummary = calculateSummaryFromReports(dashboardReports);

        dashboardSeverity = {
            total_reports: dashboardReports.length,
            severity_distribution:
                calculateSeverityCounts(dashboardReports)
        };
    }

    updateStatistics();

    displayReports();

    renderMapMarkers();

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

    // DBSCAN integration will provide the actual cluster count.
    document.getElementById("totalClusters").textContent = "—";
}


/* =========================================
   8. REPORT TABLE
========================================= */

function displayReports() {

    const tableBody = document.getElementById("reportsTableBody");

    if (!tableBody) return;

    tableBody.innerHTML = "";

    if (dashboardReports.length === 0) {

        const row = document.createElement("tr");

        const cell = document.createElement("td");

        cell.colSpan = 6;

        cell.textContent = "No reports available.";

        cell.style.textAlign = "center";

        row.appendChild(cell);

        tableBody.appendChild(row);

        return;
    }

    dashboardReports.forEach(report => {

        const row = document.createElement("tr");

        const severityClass = report.severity.toLowerCase();

        const values = [
            `#${report.id}`,
            report.event,
            report.location,
            report.severity,
            report.source,
            report.status
        ];

        values.forEach((value, index) => {

            const cell = document.createElement("td");

            if (index === 3 && report.severity !== "Unassigned") {

                const badge = document.createElement("span");

                badge.className = `severity-badge ${severityClass}`;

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
   9. MAP INITIALIZATION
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
   10. HTML ESCAPING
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
   11. GROUPED MAP MARKERS
========================================= */

function renderMapMarkers() {

    if (!map) return;

    // Remove previously displayed markers.
    reportMarkers.forEach(marker => map.removeLayer(marker));

    reportMarkers = [];

    const severityColors = {
        Low: "#35A56B",
        Medium: "#E9A23B",
        High: "#D9534F",
        Unassigned: "#7A8580"
    };

    // Group reports with identical GPS coordinates.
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

    // Create one marker for each unique location.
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

        // Show all reports when the marker is clicked.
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

    // Fit map around all unique report locations.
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
   12. STREET / SATELLITE SWITCHING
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
   13. ANALYTICS CHARTS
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
   14. CSV EXPORT
========================================= */

function exportReports() {

    window.location.href = "/api/reports/export";
}


/* =========================================
   15. BUTTON EVENTS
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
   16. START DASHBOARD
========================================= */

document.addEventListener("DOMContentLoaded", async function () {

    initializeMap();

    setupMapLayerSelector();

    setupButtons();

    await loadDashboardData();

    console.log(
        usingDemoFallback
            ? "RoadWatch is displaying fallback demo data."
            : "RoadWatch dashboard initialized with live backend data."
    );
});
