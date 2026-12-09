from flask import Blueprint, render_template, session, redirect, url_for

from models.database import get_db_connection
from models.feedback import get_all_feedback

reports_bp = Blueprint("reports", __name__)


@reports_bp.route("/admin/reports")
def admin_reports():

    is_admin = bool(session.get("is_admin"))
    user_id = session.get("user_id")
    if not is_admin and not user_id:
        return redirect(url_for("admin.admin_login"))

    conn = get_db_connection()

    try:
        if is_admin:
            scope_clause = ""
            parameters = ()
        else:
            scope_clause = " WHERE user_id = ?"
            parameters = (user_id,)

        total = conn.execute(
            f"SELECT COUNT(*) FROM complaints{scope_clause}",
            parameters,
        ).fetchone()[0]

        counts = {
            row["status"]: row["count"]
            for row in conn.execute(
                f"""
                SELECT status, COUNT(*) AS count
                FROM complaints{scope_clause}
                GROUP BY status
                """,
                parameters,
            ).fetchall()
        }

    finally:
        conn.close()

    feedback = get_all_feedback() if is_admin else []

    return render_template(
        "reports.html",
        total=total,
        pending=counts.get("Pending", 0),
        in_progress=counts.get("In Progress", 0),
        resolved=counts.get("Resolved", 0),
        rejected=counts.get("Rejected", 0),
        feedback=feedback,
        is_admin=is_admin,
    )
