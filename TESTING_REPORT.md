# Testing report

The pytest suite uses temporary SQLite databases under `tmp_path`, so test
runs do not change the project's `complaints.db`.

The suite covers registration and login, password hashing, input validation,
profile access, complaint submission and persistence, admin authentication,
admin status/department/response updates, student-visible status history, and
database initialization.

Run all tests from the project folder:

```powershell
pytest -v
```

Latest run: **35 tests collected, 35 passed, 0 failed** (14.13 seconds).

| Test file | Tests passed |
|---|---:|
| `test_admin.py` | 3 |
| `test_auth.py` | 11 |
| `test_complaints.py` | 11 |
| `test_database.py` | 5 |
| `test_integration.py` | 2 |
| `test_user.py` | 3 |
| **Total** | **35** |

The full-flow integration test covers registration, login, complaint
submission, admin resolution and response, student details and feedback,
duplicate feedback rejection, admin and student report counts, and logout.
Password recovery tests verify token storage and expiry, password hashing,
token reuse rejection, and expired-link rejection.
