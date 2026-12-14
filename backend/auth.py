
import hashlib
import os
import secrets
import smtplib

from datetime import datetime, timedelta, timezone
from email.message import EmailMessage

from flask import Blueprint, jsonify, request, session
from itsdangerous import URLSafeTimedSerializer, BadSignature, SignatureExpired
from werkzeug.security import generate_password_hash, check_password_hash

from backend.database import get_db_connection


auth = Blueprint("auth", __name__, url_prefix="/auth")

RESET_TOKEN_MAX_AGE = 30 * 60  # 30 minutes


# --------------------------------------------------
# COMMON HELPERS
# --------------------------------------------------

def get_token_serializer():
    from flask import current_app

    return URLSafeTimedSerializer(
        current_app.config["SECRET_KEY"],
        salt="roadwatch-password-reset"
    )


def hash_token(token):
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def get_employee_by_email(email):
    connection = get_db_connection()

    try:
        return connection.execute(
            """
            SELECT *
            FROM municipal_employees
            WHERE email = ?
            """,
            (email,)
        ).fetchone()
    finally:
        connection.close()


def is_employee_authenticated():
    return bool(session.get("employee_id"))



def send_reset_email(email, reset_link):
    smtp_host = os.getenv("SMTP_HOST")
    smtp_port = int(os.getenv("SMTP_PORT", "587"))
    smtp_username = os.getenv("SMTP_USERNAME")
    smtp_password = os.getenv("SMTP_PASSWORD", "").replace(" ", "")
    smtp_sender = os.getenv("SMTP_SENDER", smtp_username)

    if not all([smtp_host, smtp_username, smtp_password, smtp_sender]):
        print("[EMAIL ERROR] SMTP configuration is incomplete.")
        return False

    message = EmailMessage()
    message["Subject"] = "RoadWatch Password Reset"
    message["From"] = smtp_sender
    message["To"] = email

    message.set_content(
        f"""
Hello,

A password reset was requested for your RoadWatch employee account.

Use the following link to reset your password:

{reset_link}

This link expires in 30 minutes and can only be used once.

If you did not request this, you can ignore this email.

RoadWatch Team
"""
    )

    try:
        print("[EMAIL] Connecting to Gmail SMTP...")

        with smtplib.SMTP(smtp_host, smtp_port, timeout=20) as server:
            server.starttls()
            print("[EMAIL] Secure connection established.")

            server.login(smtp_username, smtp_password)
            print("[EMAIL] Gmail authentication successful.")

            server.send_message(message)

        print("[EMAIL] Password reset email accepted by SMTP server.")
        return True

    except Exception as error:
        print(f"[EMAIL ERROR] {type(error).__name__}: {error}")
        return False

# --------------------------------------------------
# EMPLOYEE LOGIN
# --------------------------------------------------

@auth.route("/login", methods=["POST"])
def employee_login():

    data = request.get_json(silent=True) or {}

    email = str(data.get("email", "")).strip().lower()
    password = data.get("password", "")

    if not email or not isinstance(password, str) or not password:
        return jsonify({
            "success": False,
            "message": "Enter your email and password."
        }), 400

    employee = get_employee_by_email(email)

    if (
        employee is None
        or not employee["is_active"]
        or not check_password_hash(employee["password_hash"], password)
    ):
        return jsonify({
            "success": False,
            "message": "Invalid email or password."
        }), 401

    session.clear()

    session["employee_id"] = employee["employee_id"]
    session["employee_email"] = employee["email"]
    session["employee_role"] = employee["role"]

    return jsonify({
        "success": True,
        "message": "Login successful.",
        "employee": {
            "email": employee["email"],
            "role": employee["role"]
        }
    })


# --------------------------------------------------
# EMPLOYEE LOGOUT
# --------------------------------------------------

@auth.route("/logout", methods=["POST"])
def employee_logout():

    session.clear()

    return jsonify({
        "success": True,
        "message": "Logged out successfully."
    })


# --------------------------------------------------
# FORGOT PASSWORD
# --------------------------------------------------

@auth.route("/forgot-password", methods=["POST"])
def forgot_password():

    data = request.get_json(silent=True) or {}

    email = str(data.get("email", "")).strip().lower()

    if not email:
        return jsonify({
            "success": False,
            "message": "Enter your registered email address."
        }), 400

    employee = get_employee_by_email(email)

    # Use the same response whether the account exists or not.
    generic_message = (
        "If an active employee account exists for this email, "
        "password reset instructions will be sent."
    )

    if employee is None or not employee["is_active"]:
        return jsonify({
            "success": True,
            "message": generic_message
        })

    serializer = get_token_serializer()

    token = serializer.dumps({
        "employee_id": employee["employee_id"],
        "nonce": secrets.token_urlsafe(16)
    })

    token_digest = hash_token(token)

    expires_at = (
        datetime.now(timezone.utc) +
        timedelta(seconds=RESET_TOKEN_MAX_AGE)
    ).isoformat()

    connection = get_db_connection()

    try:
        connection.execute(
            """
            INSERT INTO password_reset_tokens
            (employee_id, token_hash, expires_at)
            VALUES (?, ?, ?)
            """,
            (employee["employee_id"], token_digest, expires_at)
        )

        connection.commit()

    finally:
        connection.close()

    from flask import request as flask_request

    reset_link = (
        flask_request.url_root.rstrip("/") +
        "/reset-password/" + token
    )

    email_sent = send_reset_email(email, reset_link)

    if not email_sent:
        connection = get_db_connection()

        try:
            connection.execute(
                """
                DELETE FROM password_reset_tokens
                WHERE token_hash = ?
                """,
                (token_digest,)
            )
            connection.commit()
        finally:
            connection.close()

    return jsonify({
        "success": True,
        "message": generic_message
    })


# --------------------------------------------------
# RESET PASSWORD
# --------------------------------------------------

@auth.route("/reset-password/<token>", methods=["POST"])
def reset_password(token):

    data = request.get_json(silent=True) or {}

    new_password = data.get("password", "")
    confirm_password = data.get("confirm_password", "")

    if not isinstance(new_password, str):
        return jsonify({
            "success": False,
            "message": "Invalid password."
        }), 400

    if len(new_password) < 12:
        return jsonify({
            "success": False,
            "message": "Password must contain at least 12 characters."
        }), 400

    if new_password != confirm_password:
        return jsonify({
            "success": False,
            "message": "Passwords do not match."
        }), 400

    try:
        payload = get_token_serializer().loads(
            token,
            max_age=RESET_TOKEN_MAX_AGE
        )

    except SignatureExpired:
        return jsonify({
            "success": False,
            "message": "This reset link has expired."
        }), 400

    except BadSignature:
        return jsonify({
            "success": False,
            "message": "Invalid password reset link."
        }), 400

    connection = get_db_connection()

    try:
        token_record = connection.execute(
            """
            SELECT *
            FROM password_reset_tokens
            WHERE token_hash = ?
              AND employee_id = ?
              AND used_at IS NULL
            """,
            (hash_token(token), payload["employee_id"])
        ).fetchone()

        if token_record is None:
            return jsonify({
                "success": False,
                "message": "This reset link is invalid or already used."
            }), 400

        expiry = datetime.fromisoformat(token_record["expires_at"])

        if expiry <= datetime.now(timezone.utc):
            return jsonify({
                "success": False,
                "message": "This reset link has expired."
            }), 400

        password_hash = generate_password_hash(new_password)

        connection.execute(
            """
            UPDATE municipal_employees
            SET password_hash = ?
            WHERE employee_id = ?
            """,
            (password_hash, payload["employee_id"])
        )

        connection.execute(
            """
            UPDATE password_reset_tokens
            SET used_at = ?
            WHERE employee_id = ?
            """,
            (
                datetime.now(timezone.utc).isoformat(),
                payload["employee_id"]
            )
        )

        connection.commit()

        return jsonify({
            "success": True,
            "message": "Password changed successfully. Please log in."
        })

    finally:
        connection.close()
