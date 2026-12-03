# Student Complaint Management System

A Flask application for students to register, submit and track complaints, and
for administrators to review submissions, update their status, and respond.

## Run locally

From the project folder, create and activate a virtual environment, then install
the requirements:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Set a private session key and administrator credentials for your local
session, then start the server:

```powershell
$env:SECRET_KEY = (python -c "import secrets; print(secrets.token_hex(32))")
$env:ADMIN_USERNAME = "admin"
$env:ADMIN_PASSWORD = "choose-a-strong-password"
python app.py
```

Open `http://127.0.0.1:5000`. The app creates `complaints.db` next to `app.py`
when it is missing. The admin password is intentionally not set by default;
set the environment values before attempting an administrator login.

To let other devices on your trusted Wi-Fi use it, run `python app.py` and open
`http://MY-IP:5000` from those devices. See [DEPLOY.md](./DEPLOY.md) for the
network steps and the full PythonAnywhere guide.

## Tests

```powershell
python -m pytest -v
```

The tests use temporary SQLite databases and do not write to the project
database.
