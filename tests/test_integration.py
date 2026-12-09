import re

from models.database import get_db_connection


def test_student_registration_login_and_complaint_submission(client, app):
    student = {
        "name": "Integration Student",
        "email": "integration@example.test",
        "password": "integration-password",
    }

    registration = client.post("/register", data=student)
    assert registration.status_code == 302

    login = client.post(
        "/login",
        data={"email": student["email"], "password": student["password"]},
    )
    assert login.status_code == 302

    submission_page = client.get("/submit-complaint")
    assert submission_page.status_code == 200
    assert b"Submit Student Complaint" in submission_page.data

    submission = client.post(
        "/submit-complaint",
        data={
            "category": "IT",
            "description": "Unable to access the student portal",
        },
    )
    assert submission.status_code == 200
    match = re.search(
        rb"Unique Complaint ID is: <strong>(CMP-[A-F0-9]{8})</strong>",
        submission.data,
    )
    assert match is not None
    complaint_id = match.group(1).decode()

    with app.app_context():
        conn = get_db_connection()
        try:
            complaint = conn.execute(
                """
                SELECT complaints.complaint_id, complaints.category,
                       complaints.description, users.email
                FROM complaints
                JOIN users ON users.id = complaints.user_id
                WHERE complaints.complaint_id = ?
                """,
                (complaint_id,),
            ).fetchone()
        finally:
            conn.close()

    assert complaint["complaint_id"] == complaint_id
    assert complaint["category"] == "IT"
    assert complaint["description"] == "Unable to access the student portal"
    assert complaint["email"] == student["email"]


def test_full_student_admin_feedback_and_reports_flow(client, app):
    student = {
        "name": "Full Flow Student",
        "email": "full-flow@example.test",
        "password": "full-flow-password",
    }

    registration = client.post("/register", data=student)
    assert registration.status_code == 302
    login = client.post(
        "/login",
        data={"email": student["email"], "password": student["password"]},
    )
    assert login.status_code == 302

    submission = client.post(
        "/submit-complaint",
        data={
            "category": "IT",
            "description": "Unable to access the student portal",
        },
    )
    match = re.search(
        rb"Unique Complaint ID is: <strong>(CMP-[A-F0-9]{8})</strong>",
        submission.data,
    )
    assert match is not None
    complaint_id = match.group(1).decode()

    app.config.update(
        ADMIN_USERNAME="demo-admin",
        ADMIN_PASSWORD="demo-admin-password",
    )
    admin_client = app.test_client()
    admin_login = admin_client.post(
        "/admin-login",
        data={
            "username": "demo-admin",
            "password": "demo-admin-password",
        },
    )
    assert admin_login.status_code == 302
    update = admin_client.post(
        f"/admin/complaints/{complaint_id}",
        data={
            "status": "Resolved",
            "department": "IT",
            "admin_response": "Portal access has been restored.",
        },
    )
    assert update.status_code == 302

    details = client.get(f"/complaint/{complaint_id}")
    assert details.status_code == 200
    assert b"Resolved" in details.data
    assert b"Portal access has been restored." in details.data
    assert b"Give feedback" in details.data

    feedback = client.post(
        f"/feedback/{complaint_id}",
        data={"rating": "5", "comment": "  Helpful  "},
    )
    assert feedback.status_code == 302
    second_feedback = client.post(
        f"/feedback/{complaint_id}",
        data={"rating": "4", "comment": "Another rating"},
        follow_redirects=True,
    )
    assert b"Feedback already submitted." in second_feedback.data

    admin_report = admin_client.get("/admin/reports")
    assert admin_report.status_code == 200
    assert b"<strong>1</strong>" in admin_report.data
    assert b"5/5" in admin_report.data
    student_report = client.get("/admin/reports")
    assert student_report.status_code == 200
    assert b"My complaint report" in student_report.data
    assert b"<strong>1</strong>" in student_report.data

    logout = client.get("/logout")
    assert logout.status_code == 302
    with client.session_transaction() as session:
        assert not session
