from flask import (
    Blueprint, render_template, session,
    request, abort, redirect, url_for
)
from models.database import get_db_connection
from models.feedback import get_feedback_by_complaint

tracking_bp = Blueprint("tracking", __name__)


@tracking_bp.route("/my-complaints")
def my_complaints():

    uid = session.get("user_id")

    if not uid:
        return redirect(url_for("auth.login"))

    q = request.args.get("q", "").strip()

    conn = get_db_connection()

    try:
        if q:
            rows = conn.execute(
                """
                SELECT complaints.*, feedback.rating AS feedback_rating
                FROM complaints
                LEFT JOIN feedback
                    ON feedback.complaint_id = complaints.complaint_id
                WHERE complaints.user_id = ? AND complaints.complaint_id LIKE ?
                ORDER BY complaints.created_at DESC
                """,
                (uid, "%" + q + "%")
            ).fetchall()

        else:
            rows = conn.execute(
                """
                SELECT complaints.*, feedback.rating AS feedback_rating
                FROM complaints
                LEFT JOIN feedback
                    ON feedback.complaint_id = complaints.complaint_id
                WHERE complaints.user_id = ?
                ORDER BY complaints.created_at DESC
                """,
                (uid,)
            ).fetchall()

    finally:
        conn.close()

    return render_template(
        "my_complaints.html",
        complaints=rows,
        q=q
    )


@tracking_bp.route("/complaint/<complaint_id>")
def complaint_details(complaint_id):

    uid = session.get("user_id")

    if not uid:
        return redirect(url_for("auth.login"))

    conn = get_db_connection()

    try:
        c = conn.execute(
            "SELECT * FROM complaints WHERE complaint_id = ?",
            (complaint_id,)
        ).fetchone()

        if c is None:
            abort(404)

        if c["user_id"] != uid:
            abort(403)

        history = conn.execute(
            """
            SELECT * FROM status_history
            WHERE complaint_id = ?
            ORDER BY id
            """,
            (complaint_id,)
        ).fetchall()
        feedback = get_feedback_by_complaint(complaint_id)

    finally:
        conn.close()

    return render_template(
        "complaint_details.html",
        c=c,
        history=history,
        feedback=feedback,
    )
