import os
import secrets
from pathlib import Path

from flask import Flask, render_template

from models.database import init_db as initialize_database
from routes.auth import auth_bp
from routes.complaints import complaints_bp
from routes.admin import admin_bp
from routes.tracking import tracking_bp
from routes.feedback import feedback_bp
from routes.reports import reports_bp

BASE_DIR = Path(__file__).resolve().parent

app = Flask(__name__)
app.config.update(
    SECRET_KEY=os.environ.get("SECRET_KEY") or secrets.token_hex(32),
    DATABASE=os.environ.get("DATABASE", str(BASE_DIR / "complaints.db")),
    ADMIN_USERNAME=os.environ.get("ADMIN_USERNAME", "admin"),
    ADMIN_PASSWORD=os.environ.get("ADMIN_PASSWORD"),
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=os.environ.get("SESSION_COOKIE_SECURE", "").lower()
    in {"1", "true", "yes"},
)


def init_db():
    with app.app_context():
        initialize_database()


app.register_blueprint(auth_bp)
app.register_blueprint(complaints_bp)
app.register_blueprint(admin_bp)
app.register_blueprint(tracking_bp)
app.register_blueprint(feedback_bp)
app.register_blueprint(reports_bp)


@app.route("/")
def home():
    return render_template("home.html")


if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=5000, debug=False)
