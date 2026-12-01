from flask import Blueprint, render_template, request, redirect, url_for, session, flash

from models.feedback import create_feedback, get_feedback_by_complaint

feedback_bp = Blueprint("feedback", __name__)


@feedback_bp.route("/feedback/<complaint_id>", methods=["GET", "POST"])
def submit_feedback(complaint_id):

    if "user_id" not in session:
        return redirect(url_for("auth.login"))

    user_id = session["user_id"]

    existing_feedback = get_feedback_by_complaint(complaint_id)

    if request.method == "POST":

        if existing_feedback:
            flash("Feedback already submitted.", "error")
            return redirect(url_for("feedback.submit_feedback",
                                    complaint_id=complaint_id))

        rating = request.form.get("rating")
        comment = request.form.get("comment", "").strip()

        success, message = create_feedback(
            complaint_id, user_id, rating, comment
        )

        flash(message, "success" if success else "error")

        if success:
            return redirect(url_for("tracking.my_complaints"))

    return render_template(
        "feedback.html",
        complaint_id=complaint_id,
        existing_feedback=existing_feedback
    )