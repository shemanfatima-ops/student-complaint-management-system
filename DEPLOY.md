# Deploy Student Support on PythonAnywhere

These steps publish the app on PythonAnywhere so people can use it without
connecting to your computer. Replace `USERNAME` with your PythonAnywhere
username wherever it appears.

## 1. Create your account

1. Go to [pythonanywhere.com](https://www.pythonanywhere.com/) and create a
   free account.
2. Confirm your email and sign in.
3. Open the **Consoles** page and start a **Bash** console.

## 2. Get the project files

In the Bash console, clone the GitHub project:

```bash
cd ~
git clone https://github.com/shemanfatima-ops/student-complaint-management-system.git
cd ~/student-complaint-management-system
```

If you prefer uploading files instead, upload the project into
`/home/USERNAME/student-complaint-management-system/` and keep the folders
(`templates`, `static`, `models`, `routes`, and `tests`) together.

## 3. Create a virtual environment and install Flask

Choose a Python version that is available in your account and select the same
version in the Web app setup. For example, with Python 3.11:

```bash
python3.11 -m venv ~/venvs/student-support
source ~/venvs/student-support/bin/activate
cd ~/student-complaint-management-system
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

If `python3.11` is not available, use an available version such as
`python3.10` or `python3.12` consistently for the virtual environment and Web
app.

## 4. Create the Web app

1. Open **Web** and choose **Add a new web app**.
2. Select your free `USERNAME.pythonanywhere.com` domain.
3. Choose **Manual configuration**, then select the Python version used above.
   Do not choose the Flask quick-start configuration.
4. On the Web page, set **Source code** to:
   `/home/USERNAME/student-complaint-management-system`
5. Set **Working directory** to that same project folder.
6. In **Virtualenv**, enter:
   `/home/USERNAME/venvs/student-support`
7. Click the WSGI configuration file link. Replace its contents with the
   following, changing `USERNAME` and all three example credential values first:

   ```python
   import os
   import sys

   project_path = "/home/USERNAME/student-complaint-management-system"
   if project_path not in sys.path:
       sys.path.insert(0, project_path)

   os.environ["SECRET_KEY"] = "PASTE_A_LONG_RANDOM_SECRET_HERE"
   os.environ["ADMIN_USERNAME"] = "choose-an-admin-name"
   os.environ["ADMIN_PASSWORD"] = "choose-a-unique-strong-password"
   os.environ["SESSION_COOKIE_SECURE"] = "true"

   from wsgi import application
   ```

   Generate a secret in the Bash console with:

   ```bash
   python -c "import secrets; print(secrets.token_hex(32))"
   ```

   Keep the secret and admin password private. Do not put them in GitHub or
   share them with students. An administrator password is not configured by
   default; the environment values above are required for an admin login.
8. (Optional) In **Static files**, add URL `/static/` and path
   `/home/USERNAME/student-complaint-management-system/static/`.
9. Press **Reload** on the Web page.

The application creates `complaints.db` in the project folder automatically
when the WSGI application starts. Keep this folder writable and make a backup
before replacing or moving an existing database.

## 5. Open the public site

Visit:

```text
https://USERNAME.pythonanywhere.com
```

The admin sign-in page is at
`https://USERNAME.pythonanywhere.com/admin-login`. Use the admin username and
password you set in the WSGI file. If you change application code or settings,
reload the web app from the **Web** page.

## Run on your Wi-Fi network (local testing)

This makes the app available to devices on the same trusted Wi-Fi network;
it does not publish it to the internet.

1. On your Windows computer, open PowerShell in the project folder and
   activate your virtual environment if you use one:

   ```powershell
   .\.venv\Scripts\Activate.ps1
   ```

2. Start the server:

   ```powershell
   python app.py
   ```

3. Run `ipconfig` in another PowerShell window and find the **IPv4 Address**
   under your Wi-Fi adapter (for example, `192.168.1.25`).
4. On another device connected to that same Wi-Fi, visit
   `http://192.168.1.25:5000`, replacing the example address with your
   computer's address.
5. If Windows Firewall asks, allow Python on **Private networks only**. Stop
   the server with `Ctrl+C` when you finish.
