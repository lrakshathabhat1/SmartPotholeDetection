
from flask import Flask, render_template

app = Flask(
    __name__,
    template_folder="frontend/templates",
    static_folder="frontend/static"
)


@app.route("/")
def dashboard():
    return render_template("dashboard.html")


@app.route("/api/health")
def health():
    return {
        "status": "success",
        "message": "RoadWatch backend is running"
    }


if __name__ == "__main__":
    app.run(debug=True)
