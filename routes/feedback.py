from flask import (
    Blueprint,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from models.database import get_db_connection
from models.feedback import create_feedback, get_feedback_by_complaint

feedback_bp = Blueprint("feedback", __name__)


@feedback_bp.route("/feedback/<complaint_id>", methods=["GET", "POST"])
def submit_feedback(complaint_id):

    if "user_id" not in session:
        flash("Please sign in to submit feedback.", "error")
        return redirect(url_for("auth.login"))

    user_id = session["user_id"]

    conn = get_db_connection()
    try:
        complaint = conn.execute(
            "SELECT user_id, status FROM complaints WHERE complaint_id = ?",
            (complaint_id,),
        ).fetchone()
    finally:
        conn.close()

    if complaint is None:
        flash("Complaint not found.", "error")
        return redirect(url_for("tracking.my_complaints"))
    if complaint["user_id"] != user_id:
        flash("You can only leave feedback for your own complaints.", "error")
        return redirect(url_for("tracking.my_complaints"))
    if complaint["status"] != "Resolved":
        flash("Feedback is available after a complaint is resolved.", "error")
        return redirect(url_for("tracking.my_complaints"))

    existing_feedback = get_feedback_by_complaint(complaint_id)

    if request.method == "POST":

        if existing_feedback:
            flash("Feedback already submitted.", "error")
            return redirect(url_for("feedback.submit_feedback",
                                    complaint_id=complaint_id))

        rating = request.form.get("rating")
        comment = request.form.get("comment", "").strip()
        if len(comment) > 2000:
            flash("Feedback must be 2,000 characters or fewer.", "error")
            return render_template(
                "feedback.html",
                complaint_id=complaint_id,
                existing_feedback=existing_feedback,
            ), 400

        success, message = create_feedback(
            complaint_id, user_id, rating, comment
        )

        flash(message, "success" if success else "error")

        if success:
            return redirect(url_for("tracking.my_complaints"))

    return render_template(
        "feedback.html",
        complaint_id=complaint_id,
        existing_feedback=existing_feedback,
    )
