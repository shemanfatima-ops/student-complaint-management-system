import re

from models.database import get_db_connection


def test_valid_complaint_submission_returns_generated_id(
    authenticated_client,
):
    response = authenticated_client.post(
        "/submit-complaint",
        data={
            "category": "Facilities",
            "description": "Broken classroom projector",
        },
    )

    assert response.status_code == 200
    match = re.search(
        rb"Unique Complaint ID is: <strong>(CMP-[A-F0-9]{8})</strong>",
        response.data,
    )
    assert match is not None


def test_complaint_with_empty_fields_is_rejected(authenticated_client):
    response = authenticated_client.post(
        "/submit-complaint",
        data={"category": " ", "description": "   "},
    )

    assert response.status_code == 400
    assert b"All fields are required!" in response.data


def test_complaint_with_unknown_category_is_rejected(authenticated_client):
    response = authenticated_client.post(
        "/submit-complaint",
        data={
            "category": "Something else",
            "description": "A valid description",
        },
        follow_redirects=True,
    )

    assert response.status_code == 400
    assert b"Choose a valid category." in response.data


def test_submitted_complaint_is_saved_with_logged_in_student(
    authenticated_client, app
):
    response = authenticated_client.post(
        "/submit-complaint",
        data={
            "category": "Academics",
            "description": "Need help with course registration",
        },
    )
    complaint_id = re.search(
        rb"Unique Complaint ID is: <strong>(CMP-[A-F0-9]{8})</strong>",
        response.data,
    ).group(1).decode()

    with authenticated_client.session_transaction() as session:
        student_id = session["user_id"]
    with app.app_context():
        conn = get_db_connection()
        try:
            complaint = conn.execute(
                """
                SELECT complaint_id, user_id, category, description, status
                FROM complaints WHERE complaint_id = ?
                """,
                (complaint_id,),
            ).fetchone()
        finally:
            conn.close()

    assert complaint["complaint_id"] == complaint_id
    assert complaint["user_id"] == student_id
    assert complaint["category"] == "Academics"
    assert complaint["description"] == "Need help with course registration"
    assert complaint["status"] == "Pending"


def test_complaint_submission_requires_login(client):
    response = client.get("/submit-complaint")

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/login")


def _submit_and_resolve_complaint(authenticated_client, app):
    submission = authenticated_client.post(
        "/submit-complaint",
        data={"category": "IT", "description": "Portal access is unavailable"},
    )
    complaint_id = re.search(
        rb"Unique Complaint ID is: <strong>(CMP-[A-F0-9]{8})</strong>",
        submission.data,
    ).group(1).decode()

    app.config.update(
        ADMIN_USERNAME="reviewer",
        ADMIN_PASSWORD="secure-admin-pass",
    )
    admin_client = app.test_client()
    admin_client.post(
        "/admin-login",
        data={"username": "reviewer", "password": "secure-admin-pass"},
    )
    admin_client.post(
        f"/admin/complaints/{complaint_id}",
        data={
            "status": "Resolved",
            "department": "IT",
            "admin_response": "Access has been restored.",
        },
    )
    return complaint_id


def test_feedback_link_shows_rating_after_single_submission(
    authenticated_client, app
):
    complaint_id = _submit_and_resolve_complaint(authenticated_client, app)
    detail_url = f"/complaint/{complaint_id}"

    before_submission = authenticated_client.get(detail_url)
    assert b"Give feedback" in before_submission.data
    assert b"Feedback submitted" not in before_submission.data
    complaint_list = authenticated_client.get("/my-complaints")
    assert b"Give feedback" in complaint_list.data

    feedback_response = authenticated_client.post(
        f"/feedback/{complaint_id}",
        data={"rating": "5", "comment": "  Helpful response  "},
    )
    assert feedback_response.status_code == 302

    for path in (detail_url, "/my-complaints"):
        page = authenticated_client.get(path)
        assert b"Feedback submitted" in page.data
        assert b"5/5" in page.data
        assert b"Give feedback" not in page.data

    duplicate = authenticated_client.post(
        f"/feedback/{complaint_id}",
        data={"rating": "4", "comment": "A second rating"},
        follow_redirects=True,
    )
    assert b"Feedback already submitted." in duplicate.data

    with app.app_context():
        conn = get_db_connection()
        try:
            feedback = conn.execute(
                "SELECT rating, comment FROM feedback WHERE complaint_id = ?",
                (complaint_id,),
            ).fetchone()
        finally:
            conn.close()
    assert feedback["rating"] == 5
    assert feedback["comment"] == "Helpful response"


def test_feedback_requires_login(client):
    response = client.get("/feedback/any-id", follow_redirects=True)

    assert response.status_code == 200
    assert response.request.path == "/login"
    assert b"Please sign in to submit feedback." in response.data


def test_feedback_rejects_rating_outside_one_to_five(
    authenticated_client, app
):
    complaint_id = _submit_and_resolve_complaint(authenticated_client, app)

    response = authenticated_client.post(
        f"/feedback/{complaint_id}",
        data={"rating": "6", "comment": "Out of range"},
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert b"Rating must be between 1 and 5." in response.data
    with app.app_context():
        conn = get_db_connection()
        try:
            feedback = conn.execute(
                "SELECT id FROM feedback WHERE complaint_id = ?",
                (complaint_id,),
            ).fetchone()
        finally:
            conn.close()
    assert feedback is None


def test_feedback_rejects_pending_complaint(authenticated_client):
    submission = authenticated_client.post(
        "/submit-complaint",
        data={"category": "IT", "description": "Portal access is unavailable"},
    )
    complaint_id = re.search(
        rb"Unique Complaint ID is: <strong>(CMP-[A-F0-9]{8})</strong>",
        submission.data,
    ).group(1).decode()

    response = authenticated_client.get(
        f"/feedback/{complaint_id}",
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert (
        b"Feedback is available after a complaint is resolved."
        in response.data
    )
    assert b"Submit Your Feedback" not in response.data


def test_feedback_rejects_another_students_complaint(
    authenticated_client, app
):
    complaint_id = _submit_and_resolve_complaint(authenticated_client, app)
    other_student = app.test_client()
    other_student.post(
        "/register",
        data={
            "name": "Other Student",
            "email": "other@example.test",
            "password": "other-password",
        },
    )
    other_student.post(
        "/login",
        data={"email": "other@example.test", "password": "other-password"},
    )

    response = other_student.get(
        f"/feedback/{complaint_id}",
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert (
        b"You can only leave feedback for your own complaints."
        in response.data
    )
    assert b"Submit Your Feedback" not in response.data


def test_student_report_counts_own_complaints(authenticated_client):
    authenticated_client.post(
        "/submit-complaint",
        data={"category": "IT", "description": "Portal access is unavailable"},
    )

    response = authenticated_client.get("/admin/reports")

    assert response.status_code == 200
    assert b"My complaint report" in response.data
    assert b"<strong>1</strong>" in response.data
    assert b"Feedback received" not in response.data
