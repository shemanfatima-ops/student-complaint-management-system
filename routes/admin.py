
from functools import wraps
from hmac import compare_digest
from flask import (
    Blueprint, current_app, render_template, request, redirect, url_for,
    session, flash, abort
)
from models.database import get_db_connection

admin_bp = Blueprint("admin", __name__)
STATUSES = {"Pending", "In Progress", "Resolved", "Rejected"}
DEPARTMENTS = {"IT", "Administration", "Examination", "Accounts", "Unassigned"}


def admin_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("is_admin"):
            return redirect(url_for("admin.admin_login"))
        return view(*args, **kwargs)
    return wrapped


@admin_bp.route("/admin-login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        username = request.form.get("username", "")
        password = request.form.get("password", "")

        expected_username = current_app.config["ADMIN_USERNAME"]
        expected_password = current_app.config["ADMIN_PASSWORD"]
        valid_lengths = len(username) <= 80 and len(password) <= 256
        valid_credentials = (
            expected_username is not None
            and expected_password is not None
            and valid_lengths
            and compare_digest(username, expected_username)
            and compare_digest(password, expected_password)
        )
        if valid_credentials:
            session.clear()
            session["is_admin"] = True
            flash("Admin login successful.", "success")
            return redirect(url_for("admin.dashboard"))

        flash("Invalid admin username or password.", "error")

    return render_template("admin_login.html")


@admin_bp.route("/admin-logout")
def admin_logout():
    session.pop("is_admin", None)
    return redirect(url_for("admin.admin_login"))


@admin_bp.route("/admin")
@admin_required
def dashboard():
    conn = get_db_connection()
    try:
        counts = {}
        for status in ["Pending", "In Progress", "Resolved", "Rejected"]:
            counts[status] = conn.execute(
                "SELECT COUNT(*) FROM complaints WHERE status = ?",
                (status,)
            ).fetchone()[0]

        total = conn.execute(
            "SELECT COUNT(*) FROM complaints"
        ).fetchone()[0]
    finally:
        conn.close()

    return render_template(
        "admin_dashboard.html",
        total=total,
        pending=counts["Pending"],
        in_progress=counts["In Progress"],
        resolved=counts["Resolved"],
        rejected=counts["Rejected"]
    )


@admin_bp.route("/admin/complaints")
@admin_required
def manage_complaints():
    conn = get_db_connection()
    try:
        complaints = conn.execute(
            """
            SELECT complaints.*, users.name AS student_name,
                   users.email AS student_email
            FROM complaints
            LEFT JOIN users ON users.id = complaints.user_id
            ORDER BY complaints.created_at DESC
            """
        ).fetchall()
    finally:
        conn.close()

    return render_template(
        "manage_complaints.html",
        complaints=complaints
    )


@admin_bp.route("/admin/complaints/<complaint_id>", methods=["GET", "POST"])
@admin_required
def complaint_details(complaint_id):
    conn = get_db_connection()
    try:
        complaint = conn.execute(
            """
            SELECT complaints.*, users.name AS student_name,
                   users.email AS student_email
            FROM complaints
            LEFT JOIN users ON users.id = complaints.user_id
            WHERE complaints.complaint_id = ?
            """,
            (complaint_id,)
        ).fetchone()

        if complaint is None:
            abort(404)

        if request.method == "POST":
            status = request.form.get("status", "")
            department = request.form.get("department", "").strip()
            response = request.form.get("admin_response", "").strip()

            if status not in STATUSES:
                flash("Invalid status.", "error")
            elif department not in DEPARTMENTS:
                flash("Choose a valid department.", "error")
            elif len(response) > 2000:
                flash(
                    "Admin response must be 2,000 characters or fewer.",
                    "error",
                )
            else:
                status_changed = status != complaint["status"]
                conn.execute("""
                    UPDATE complaints
                    SET status = ?, department = ?, admin_response = ?
                    WHERE complaint_id = ?
                """, (status, department, response, complaint_id))
                if status_changed:
                    conn.execute(
                        """
                        INSERT INTO status_history (complaint_id, status, note)
                        VALUES (?, ?, ?)
                        """,
                        (
                            complaint_id,
                            status,
                            response or "Status updated by an administrator",
                        ),
                    )
                conn.commit()
                flash("Complaint updated successfully.", "success")
                return redirect(url_for(
                    "admin.complaint_details",
                    complaint_id=complaint_id
                ))
    finally:
        conn.close()

    return render_template(
        "admin_complaint_details.html",
        complaint=complaint
    )
