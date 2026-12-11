
from flask import Flask, render_template
from flask_cors import CORS

from config import Config
from backend.database import initialize_database
from backend.routes import api

app = Flask(
    __name__,
    template_folder="frontend/templates",
    static_folder="frontend/static"
)

# Load application configuration
app.config.from_object(Config)

# Enable API access from the frontend
CORS(app)
app.register_blueprint(api)

# Initialize SQLite database
initialize_database()


@app.route("/")
def dashboard():
    return render_template("dashboard.html")


@app.route("/api/health")
def health():
    return {
        "success": True,
        "message": "RoadWatch backend is running"
    }


if __name__ == "__main__":
    app.run(debug=True)
