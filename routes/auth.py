import hashlib
import re
import secrets
import sqlite3
from datetime import datetime, timedelta, timezone

from flask import (
    Blueprint,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from werkzeug.security import generate_password_hash, check_password_hash
from models.database import get_db_connection

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not name or not email or not password:
            flash("Please fill in all fields.", "error")
            return redirect(url_for("auth.register"))
        if len(name) > 100:
            flash("Name must be 100 characters or fewer.", "error")
            return redirect(url_for("auth.register"))
        valid_email = re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email)
        if len(email) > 254 or not valid_email:
            flash("Enter a valid email address.", "error")
            return redirect(url_for("auth.register"))
        if len(password) < 8 or len(password) > 128:
            flash(
                "Password must be between 8 and 128 characters.",
                "error",
            )
            return redirect(url_for("auth.register"))

        conn = get_db_connection()

        try:
            conn.execute(
                "INSERT INTO users (name, email, password_hash) "
                "VALUES (?, ?, ?)",
                (name, email, generate_password_hash(password)),
            )
            conn.commit()
            flash("Registration successful. Please log in.", "success")
            return redirect(url_for("auth.login"))
        except sqlite3.IntegrityError:
            flash("This email is already registered.", "error")
            return redirect(url_for("auth.register"))
        finally:
            conn.close()

    return render_template("register.html")


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not email or not password or len(password) > 128:
            flash("Enter a valid email address and password.", "error")
            return render_template("login.html"), 400

        conn = get_db_connection()
        try:
            user = conn.execute(
                "SELECT * FROM users WHERE email = ?", (email,)
            ).fetchone()
        finally:
            conn.close()

        if user and check_password_hash(user["password_hash"], password):
            session.clear()
            session["user_id"] = user["id"]
            session["user_name"] = user["name"]
            session["user_email"] = user["email"]
            flash("Welcome back!", "success")
            return redirect(url_for("auth.profile"))

        flash("Invalid email or password.", "error")

    return render_template("login.html")


@auth_bp.route("/profile")
def profile():
    if "user_id" not in session:
        return redirect(url_for("auth.login"))

    return render_template(
        "profile.html",
        name=session["user_name"],
        email=session["user_email"],
    )


@auth_bp.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        valid_email = re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email)
        if not email or len(email) > 254 or not valid_email:
            flash("Enter a valid email address.", "error")
            return render_template("forgot_password.html"), 400

        conn = get_db_connection()
        try:
            user = conn.execute(
                "SELECT id FROM users WHERE email = ?",
                (email,),
            ).fetchone()
            if user:
                token = secrets.token_urlsafe(32)
                token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
                expires_at = (
                    datetime.now(timezone.utc) + timedelta(hours=1)
                ).isoformat()
                conn.execute(
                    "DELETE FROM password_reset_tokens WHERE user_id = ?",
                    (user["id"],),
                )
                conn.execute(
                    """
                    INSERT INTO password_reset_tokens
                        (token_hash, user_id, expires_at)
                    VALUES (?, ?, ?)
                    """,
                    (token_hash, user["id"], expires_at),
                )
                conn.commit()
                reset_url = url_for(
                    "auth.reset_password",
                    token=token,
                    _external=True,
                )
                print(f"Password reset link: {reset_url}")
        finally:
            conn.close()

        flash(
            "If an account exists for that email, a password reset link "
            "has been generated.",
            "success",
        )
        return redirect(url_for("auth.forgot_password"))

    return render_template("forgot_password.html")


@auth_bp.route("/reset-password/<token>", methods=["GET", "POST"])
def reset_password(token):
    token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
    now = datetime.now(timezone.utc).isoformat()
    conn = get_db_connection()
    try:
        if request.method == "POST":
            conn.execute("BEGIN IMMEDIATE")
        reset = conn.execute(
            """
            SELECT user_id FROM password_reset_tokens
            WHERE token_hash = ? AND expires_at > ?
            """,
            (token_hash, now),
        ).fetchone()

        if reset is None:
            flash("This password reset link is invalid or has expired.", "error")
            return redirect(url_for("auth.forgot_password"))

        if request.method == "POST":
            password = request.form.get("password", "")
            if len(password) < 8 or len(password) > 128:
                flash(
                    "Password must be between 8 and 128 characters.",
                    "error",
                )
                return render_template("reset_password.html", token=token), 400

            conn.execute(
                "UPDATE users SET password_hash = ? WHERE id = ?",
                (generate_password_hash(password), reset["user_id"]),
            )
            conn.execute(
                "DELETE FROM password_reset_tokens WHERE token_hash = ?",
                (token_hash,),
            )
            conn.commit()
            flash("Your password has been reset. Please sign in.", "success")
            return redirect(url_for("auth.login"))
    finally:
        conn.close()

    return render_template("reset_password.html", token=token)


@auth_bp.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("auth.login"))
