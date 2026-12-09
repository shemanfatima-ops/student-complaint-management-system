import re

from models.database import get_db_connection


def test_admin_login_rejects_invalid_credentials(client, app):
    app.config.update(
        ADMIN_USERNAME="reviewer",
        ADMIN_PASSWORD="secure-admin-pass",
    )

    response = client.post(
        "/admin-login",
        data={"username": "reviewer", "password": "wrong-password"},
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert b"Invalid admin username or password." in response.data
    with client.session_transaction() as session:
        assert not session.get("is_admin")


def test_admin_login_is_disabled_without_a_configured_password(client, app):
    app.config["ADMIN_PASSWORD"] = None

    response = client.post(
        "/admin-login",
        data={
            "username": app.config["ADMIN_USERNAME"],
            "password": "anything",
        },
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert b"Invalid admin username or password." in response.data
    with client.session_transaction() as session:
        assert not session.get("is_admin")


def test_admin_can_manage_and_update_student_complaint(
    authenticated_client, app
):
    app.config.update(
        ADMIN_USERNAME="reviewer",
        ADMIN_PASSWORD="secure-admin-pass",
    )
    submission = authenticated_client.post(
        "/submit-complaint",
        data={
            "category": "IT",
            "description": "The student portal is unavailable",
        },
    )
    match = re.search(
        rb"Unique Complaint ID is: <strong>(CMP-[A-F0-9]{8})</strong>",
        submission.data,
    )
    assert match is not None
    complaint_id = match.group(1).decode()

    admin_client = app.test_client()
    login = admin_client.post(
        "/admin-login",
        data={
            "username": app.config["ADMIN_USERNAME"],
            "password": app.config["ADMIN_PASSWORD"],
        },
    )
    assert login.status_code == 302
    management_page = admin_client.get("/admin/complaints")
    assert management_page.status_code == 200
    assert b"Test Student" in management_page.data
    report_page = admin_client.get("/admin/reports")
    assert report_page.status_code == 200
    assert b"Reports" in report_page.data
    assert b"feedback" in report_page.data
    assert b"<strong>1</strong>" in report_page.data

    update = admin_client.post(
        f"/admin/complaints/{complaint_id}",
        data={
            "status": "Resolved",
            "department": "IT",
            "admin_response": "The portal service has been restored.",
        },
    )
    assert update.status_code == 302
    assert update.headers["Location"].endswith(complaint_id)

    with app.app_context():
        conn = get_db_connection()
        try:
            complaint = conn.execute(
                """
                SELECT status, department, admin_response
                FROM complaints WHERE complaint_id = ?
                """,
                (complaint_id,),
            ).fetchone()
            history = conn.execute(
                """
                SELECT status, note FROM status_history
                WHERE complaint_id = ? ORDER BY id
                """,
                (complaint_id,),
            ).fetchall()
        finally:
            conn.close()

    assert complaint["status"] == "Resolved"
    assert complaint["department"] == "IT"
    assert (
        complaint["admin_response"]
        == "The portal service has been restored."
    )
    assert [entry["status"] for entry in history] == ["Pending", "Resolved"]
    assert "restored" in history[-1]["note"]

    student_view = authenticated_client.get(f"/complaint/{complaint_id}")
    assert student_view.status_code == 200
    assert b"The portal service has been restored." in student_view.data
    assert b"Resolved" in student_view.data
