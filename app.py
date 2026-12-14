
from pathlib import Path

from flask import Flask, render_template, send_from_directory
from flask_cors import CORS

from config import Config
from backend.database import initialize_database
from backend.routes import api
from backend.auth import auth


BASE_DIR = Path(__file__).resolve().parent

app = Flask(
    __name__,
    template_folder="frontend/templates",
    static_folder="frontend/static"
)

app.config.from_object(Config)

app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=False,
    PERMANENT_SESSION_LIFETIME=60 * 60 * 8
)

CORS(app)

app.register_blueprint(api)
app.register_blueprint(auth)

initialize_database()


@app.route("/")
def welcome():
    return render_template("welcome.html")


@app.route("/mobile")
def mobile_sensor():
    return send_from_directory(
        BASE_DIR / "sensor_ml",
        "mobile_sensor.html"
    )


@app.route("/login")
def login_page():
    return render_template("login.html")


@app.route("/forgot-password")
def forgot_password_page():
    return render_template("forgot_password.html")


@app.route("/reset-password/<token>")
def reset_password_page(token):
    return render_template(
        "reset_password.html",
        token=token
    )


@app.route("/dashboard")
def dashboard():
    from flask import redirect, session, url_for

    if not session.get("employee_id"):
        return redirect(url_for("login_page"))

    return render_template("dashboard.html")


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
