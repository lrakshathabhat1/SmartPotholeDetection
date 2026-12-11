
from pathlib import Path

from flask import Flask, render_template, send_from_directory
from flask_cors import CORS

from config import Config
from backend.database import initialize_database
from backend.routes import api


BASE_DIR = Path(__file__).resolve().parent

app = Flask(
    __name__,
    template_folder="frontend/templates",
    static_folder="frontend/static"
)

app.config.from_object(Config)

CORS(app)

app.register_blueprint(api)

initialize_database()


@app.route("/")
def dashboard():
    return render_template("dashboard.html")


@app.route("/mobile")
def mobile_sensor():
    return send_from_directory(
        BASE_DIR / "sensor_ml",
        "mobile_sensor.html"
    )


@app.route("/api/health")
def health():
    return {
        "success": True,
        "message": "RoadWatch backend is running"
    }


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=5000,
        debug=True
    )
