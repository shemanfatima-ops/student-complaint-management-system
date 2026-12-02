from flask import Blueprint, render_template, session, redirect, url_for

from models.database import get_db_connection
from models.feedback import get_all_feedback

reports_bp = Blueprint("reports", __name__)


@reports_bp.route("/admin/reports")
def admin_reports():

    if not session.get("is_admin"):
        return redirect(url_for("admin.admin_login"))

    conn = get_db_connection()

    try:
        total = conn.execute(
            "SELECT COUNT(*) FROM complaints"
        ).fetchone()[0]

        pending = conn.execute(
            "SELECT COUNT(*) FROM complaints WHERE status = 'Pending'"
        ).fetchone()[0]

        in_progress = conn.execute(
            "SELECT COUNT(*) FROM complaints WHERE status = 'In Progress'"
        ).fetchone()[0]

        resolved = conn.execute(
            "SELECT COUNT(*) FROM complaints WHERE status = 'Resolved'"
        ).fetchone()[0]

        rejected = conn.execute(
            "SELECT COUNT(*) FROM complaints WHERE status = 'Rejected'"
        ).fetchone()[0]

    finally:
        conn.close()

    feedback = get_all_feedback()

    return render_template(
        "reports.html",
        total=total,
        pending=pending,
        in_progress=in_progress,
        resolved=resolved,
        rejected=rejected,
        feedback=feedback
    )