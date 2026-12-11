
/* =========================================
   1. DEMO DATA
   These records are simulated examples.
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
   2. DASHBOARD STATISTICS
========================================= */

function updateStatistics() {

    const totalReports = demoReports.length;

    const totalPotholes = demoReports.filter(
        report => report.event === "Pothole"
    ).length;

    const highSeverity = demoReports.filter(
        report => report.severity === "High"
    ).length;

    // Demo cluster count. Actual count will come from DBSCAN.
    const totalClusters = 2;

    document.getElementById("totalReports").textContent = totalReports;
    document.getElementById("totalPotholes").textContent = totalPotholes;
    document.getElementById("highSeverity").textContent = highSeverity;
    document.getElementById("totalClusters").textContent = totalClusters;
}


/* =========================================
   3. REPORT TABLE
========================================= */

function displayReports() {

    const tableBody = document.getElementById("reportsTableBody");

    tableBody.innerHTML = "";

    demoReports.forEach(report => {

        const severityClass = report.severity.toLowerCase();

        const row = document.createElement("tr");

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

            if (index === 3) {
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
   4. MAP INITIALIZATION
========================================= */

let map;
let currentTileLayer;
let reportMarkers = [];

const streetLayer = L.tileLayer(
    "https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png",
    {
        attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
        maxZoom: 19
    }
);

const satelliteLayer = L.tileLayer(
    "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
    {
        attribution: "Tiles &copy; Esri — Source: Esri, Maxar, Earthstar Geographics, and the GIS User Community",
        maxZoom: 19
    }
);


function initializeMap() {

    const mapElement = document.getElementById("map");

    if (!mapElement || typeof L === "undefined") {
        console.error("Leaflet could not be loaded.");
        return;
    }

    // Centered around the illustrative demo reports.
    map = L.map("map").setView([13.9299, 75.5681], 14);

    // Street map is the default.
    currentTileLayer = streetLayer;
    currentTileLayer.addTo(map);

    addReportMarkers();

    // Fit the map around all sample reports.
    const bounds = L.featureGroup(reportMarkers).getBounds();

    if (bounds.isValid()) {
        map.fitBounds(bounds, { padding: [35, 35] });
    }
}


/* =========================================
   5. ADD REPORT MARKERS
========================================= */

function addReportMarkers() {

    if (!map) return;

    const severityColors = {
        Low: "#35A56B",
        Medium: "#E9A23B",
        High: "#D9534F"
    };

    demoReports.forEach(report => {

        const marker = L.circleMarker(
            [report.lat, report.lng],
            {
                radius: 9,
                color: "#FFFFFF",
                weight: 2,
                fillColor: severityColors[report.severity],
                fillOpacity: 0.95
            }
        );

        marker.bindPopup(`
            <div>
                <strong>Report #${report.id}</strong>
                <p>Type: ${report.event}</p>
                <p>Location: ${report.location}</p>
                <p>Severity: ${report.severity}</p>
                <p>PDI: ${report.pdi}/100</p>
                <p>Confidence: ${(report.confidence * 100).toFixed(0)}%</p>
                <p>Source: ${report.source}</p>
            </div>
        `);

        marker.addTo(map);

        reportMarkers.push(marker);
    });
}


/* =========================================
   6. STREET / SATELLITE SWITCHING
========================================= */

function setupMapLayerSelector() {

    const selector = document.getElementById("mapLayer");

    if (!selector || !map) return;

    selector.addEventListener("change", function () {

        const selectedLayer = this.value;

        map.removeLayer(currentTileLayer);

        if (selectedLayer === "satellite") {
            currentTileLayer = satelliteLayer;
        } else {
            currentTileLayer = streetLayer;
        }

        currentTileLayer.addTo(map);
    });
}


/* =========================================
   7. ANALYTICS CHARTS
========================================= */

function createCharts() {

    if (typeof Chart === "undefined") {
        console.error("Chart.js could not be loaded.");
        return;
    }

    const severityCounts = {
        Low: 0,
        Medium: 0,
        High: 0
    };

    const eventCounts = {
        Pothole: 0,
        "Speed Breaker": 0,
        "Normal Road": 0
    };

    demoReports.forEach(report => {

        severityCounts[report.severity]++;
        eventCounts[report.event]++;
    });

    new Chart(document.getElementById("severityChart"), {
        type: "doughnut",

        data: {
            labels: ["Low", "Medium", "High"],

            datasets: [{
                data: [
                    severityCounts.Low,
                    severityCounts.Medium,
                    severityCounts.High
                ],
                backgroundColor: [
                    "#35A56B",
                    "#E9A23B",
                    "#D9534F"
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


    new Chart(document.getElementById("eventChart"), {
        type: "bar",

        data: {
            labels: Object.keys(eventCounts),

            datasets: [{
                label: "Number of reports",
                data: Object.values(eventCounts),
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


/* =========================================
   8. CSV EXPORT
========================================= */

function exportReports() {

    const headings = [
        "Report ID",
        "Event Type",
        "Location",
        "Latitude",
        "Longitude",
        "Severity",
        "PDI",
        "Confidence",
        "Source",
        "Status"
    ];

    const rows = demoReports.map(report => [
        report.id,
        report.event,
        report.location,
        report.lat,
        report.lng,
        report.severity,
        report.pdi,
        report.confidence,
        report.source,
        report.status
    ]);

    const csvContent = [
        headings,
        ...rows
    ].map(row =>
        row.map(value =>
            `"${String(value).replace(/"/g, '""')}"`
        ).join(",")
    ).join("\n");

    const blob = new Blob(
        ["\uFEFF" + csvContent],
        { type: "text/csv;charset=utf-8;" }
    );

    const url = URL.createObjectURL(blob);

    const link = document.createElement("a");

    link.href = url;
    link.download = "road_quality_reports_demo.csv";

    document.body.appendChild(link);
    link.click();
    link.remove();

    URL.revokeObjectURL(url);
}


/* =========================================
   9. BUTTON EVENTS
========================================= */

function setupButtons() {

    const exportButton = document.getElementById("exportCsv");

    if (exportButton) {
        exportButton.addEventListener("click", exportReports);
    }

    const viewAllButton = document.getElementById("viewAllReports");

    if (viewAllButton) {
        viewAllButton.addEventListener("click", function () {
            document.getElementById("reports").scrollIntoView({
                behavior: "smooth"
            });
        });
    }
}


/* =========================================
   10. START DASHBOARD
========================================= */

document.addEventListener("DOMContentLoaded", function () {

    updateStatistics();

    displayReports();

    initializeMap();

    setupMapLayerSelector();

    createCharts();

    setupButtons();

    console.log("RoadWatch demo dashboard initialized.");
});
