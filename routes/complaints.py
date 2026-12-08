from flask import (
    Blueprint,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from models.complaint import save_complaint

CATEGORIES = {"Academics", "Fees", "Facilities", "Harassment", "IT"}
complaints_bp = Blueprint("complaints", __name__)


@complaints_bp.route('/submit-complaint', methods=['GET', 'POST'])
def submit_complaint():
    if "user_id" not in session:
        return redirect(url_for("auth.login"))

    if request.method == "POST":
        user_id = session["user_id"]
        category = request.form.get("category", "").strip()
        description = request.form.get("description", "").strip()

        if not category or not description:
            flash("All fields are required!", "error")
            return render_template("submit_complaint.html"), 400
        if category not in CATEGORIES:
            flash("Choose a valid category.", "error")
            return render_template("submit_complaint.html"), 400
        if len(description) > 5000:
            flash("Description must be 5,000 characters or fewer.", "error")
            return render_template("submit_complaint.html"), 400

        complaint_id = save_complaint(user_id, category, description)

        flash("Your complaint was submitted successfully.", "success")
        return render_template(
            "submission_success.html",
            complaint_id=complaint_id,
        )

    return render_template("submit_complaint.html")
