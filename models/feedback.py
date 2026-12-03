from datetime import datetime
from models.database import get_db_connection


def init_feedback_table():
    conn = get_db_connection()
    try:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS feedback (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                complaint_id TEXT NOT NULL UNIQUE,
                user_id INTEGER NOT NULL,
                rating INTEGER NOT NULL CHECK (
                    rating >= 1 AND rating <= 5
                ),
                comment TEXT,
                created_at TEXT NOT NULL,
                FOREIGN KEY (complaint_id)
                    REFERENCES complaints (complaint_id),
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
            """
        )
        conn.commit()
    finally:
        conn.close()


def create_feedback(complaint_id, user_id, rating, comment=""):
    try:
        rating = int(rating)
    except (ValueError, TypeError):
        return False, "Invalid rating."

    if not 1 <= rating <= 5:
        return False, "Rating must be between 1 and 5."

    conn = get_db_connection()
    try:
        conn.execute("BEGIN IMMEDIATE")
        complaint = conn.execute(
            """
            SELECT user_id, status
            FROM complaints
            WHERE complaint_id = ?
            """,
            (complaint_id,)
        ).fetchone()

        if not complaint:
            return False, "Complaint not found."

        if complaint["user_id"] != user_id:
            return False, "Unauthorized access."

        if complaint["status"] != "Resolved":
            return False, "Feedback is only allowed for resolved complaints."

        existing = conn.execute(
            "SELECT id FROM feedback WHERE complaint_id = ?",
            (complaint_id,)
        ).fetchone()

        if existing:
            return False, "Feedback already submitted."

        created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        conn.execute(
            """
            INSERT INTO feedback
            (complaint_id, user_id, rating, comment, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                complaint_id,
                user_id,
                rating,
                (comment or "").strip(),
                created_at,
            )
        )

        conn.commit()
        return True, "Feedback submitted successfully."

    finally:
        conn.close()


def get_feedback_by_complaint(complaint_id):
    conn = get_db_connection()
    try:
        return conn.execute(
            "SELECT * FROM feedback WHERE complaint_id = ?",
            (complaint_id,)
        ).fetchone()
    finally:
        conn.close()


def get_all_feedback():
    conn = get_db_connection()
    try:
        return conn.execute(
            """
            SELECT f.*, u.name AS student_name,
                   c.category, c.department
            FROM feedback f
            JOIN users u ON f.user_id = u.id
            JOIN complaints c ON f.complaint_id = c.complaint_id
            ORDER BY f.created_at DESC
            """
        ).fetchall()
    finally:
        conn.close()
