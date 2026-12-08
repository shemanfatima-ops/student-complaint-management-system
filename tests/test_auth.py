import hashlib
import re

from datetime import datetime, timezone

from werkzeug.security import check_password_hash

from models.database import get_db_connection


def test_valid_registration_creates_student(client, student_account, app):
    response = client.post("/register", data=student_account)

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/login")
    with app.app_context():
        from models.database import get_db_connection

        conn = get_db_connection()
        try:
            student = conn.execute(
                "SELECT name, email, password_hash FROM users WHERE email = ?",
                (student_account["email"],),
            ).fetchone()
        finally:
            conn.close()
    assert student["name"] == student_account["name"]
    assert student["password_hash"] != student_account["password"]


def test_invalid_registration_rejects_empty_fields(client):
    response = client.post(
        "/register",
        data={"name": "", "email": "student@example.test", "password": ""},
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert b"Please fill in all fields." in response.data


def test_registration_rejects_invalid_email_and_short_password(client):
    invalid_email = client.post(
        "/register",
        data={
            "name": "Student",
            "email": "not-an-email",
            "password": "long-enough",
        },
        follow_redirects=True,
    )
    assert invalid_email.status_code == 200
    assert b"Enter a valid email address." in invalid_email.data

    short_password = client.post(
        "/register",
        data={
            "name": "Student",
            "email": "student@example.test",
            "password": "short",
        },
        follow_redirects=True,
    )
    assert short_password.status_code == 200
    assert (
        b"Password must be between 8 and 128 characters."
        in short_password.data
    )


def test_duplicate_email_is_rejected(client, student_account):
    client.post("/register", data=student_account)
    duplicate = dict(student_account, name="Another Student")

    response = client.post("/register", data=duplicate, follow_redirects=True)

    assert response.status_code == 200
    assert b"This email is already registered." in response.data


def test_valid_login_sets_session(client, student_account):
    client.post("/register", data=student_account)

    response = client.post(
        "/login",
        data={
            "email": student_account["email"].upper(),
            "password": student_account["password"],
        },
    )

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/profile")
    with client.session_transaction() as session:
        assert session["user_id"] == 1
        assert session["user_name"] == student_account["name"]


def test_incorrect_password_does_not_authenticate(client, student_account):
    client.post("/register", data=student_account)

    response = client.post(
        "/login",
        data={"email": student_account["email"], "password": "incorrect"},
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert b"Invalid email or password." in response.data
    with client.session_transaction() as session:
        assert "user_id" not in session


def test_logout_clears_session(authenticated_client):
    response = authenticated_client.get("/logout")

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/login")
    with authenticated_client.session_transaction() as session:
        assert not session


def test_profile_redirects_when_not_logged_in(client):
    response = client.get("/profile")

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/login")


def test_forgot_password_saves_hashed_token_and_prints_link(
    client, student_account, app, capsys
):
    client.post("/register", data=student_account)

    response = client.post(
        "/forgot-password",
        data={"email": student_account["email"]},
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert b"If an account exists for that email" in response.data
    output = capsys.readouterr().out
    match = re.search(r"/reset-password/([A-Za-z0-9_-]+)", output)
    assert match is not None
    token_hash = hashlib.sha256(match.group(1).encode("utf-8")).hexdigest()

    with app.app_context():
        conn = get_db_connection()
        try:
            reset = conn.execute(
                "SELECT expires_at FROM password_reset_tokens "
                "WHERE token_hash = ?",
                (token_hash,),
            ).fetchone()
        finally:
            conn.close()

    assert reset is not None
    assert datetime.fromisoformat(reset["expires_at"]) > datetime.now(
        timezone.utc
    )


def test_reset_password_updates_hash_and_token_is_single_use(
    client, student_account, capsys
):
    client.post("/register", data=student_account)
    client.post("/forgot-password", data={"email": student_account["email"]})
    output = capsys.readouterr().out
    token = re.search(r"/reset-password/([A-Za-z0-9_-]+)", output).group(1)

    response = client.post(
        f"/reset-password/{token}",
        data={"password": "new-password"},
    )

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/login")
    with client.application.app_context():
        conn = get_db_connection()
        try:
            user = conn.execute(
                "SELECT password_hash FROM users WHERE email = ?",
                (student_account["email"],),
            ).fetchone()
            token_count = conn.execute(
                "SELECT COUNT(*) FROM password_reset_tokens"
            ).fetchone()[0]
        finally:
            conn.close()
    assert check_password_hash(user["password_hash"], "new-password")
    assert token_count == 0

    reused = client.post(
        f"/reset-password/{token}",
        data={"password": "another-password"},
        follow_redirects=True,
    )
    assert b"This password reset link is invalid or has expired." in reused.data


def test_expired_password_reset_token_is_rejected(
    client, student_account, app, capsys
):
    client.post("/register", data=student_account)
    client.post("/forgot-password", data={"email": student_account["email"]})
    token = re.search(
        r"/reset-password/([A-Za-z0-9_-]+)",
        capsys.readouterr().out,
    ).group(1)
    token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()

    with app.app_context():
        conn = get_db_connection()
        try:
            conn.execute(
                "UPDATE password_reset_tokens SET expires_at = ? "
                "WHERE token_hash = ?",
                ("2000-01-01T00:00:00+00:00", token_hash),
            )
            conn.commit()
        finally:
            conn.close()

    response = client.post(
        f"/reset-password/{token}",
        data={"password": "new-password"},
        follow_redirects=True,
    )

    assert b"This password reset link is invalid or has expired." in response.data
