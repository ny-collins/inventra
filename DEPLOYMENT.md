# Deploying Inventra to PythonAnywhere (Free Beginner Tier)

PythonAnywhere's free Beginner account supports Python, Django, a persistent disk for **SQLite**, and free HTTPS at `https://<your_username>.pythonanywhere.com` with **no credit card required**.

---

## 1. Upload or Clone the Code
Open a **Bash console** on PythonAnywhere and clone your repository (or upload a `.zip` of this folder and unzip it into `~/inventra`):

```bash
cd ~
git clone <your-repo-url> inventra
cd inventra
```

*(If uploading manually, ensure `.venv/` and `db.sqlite3` are excluded so PythonAnywhere builds cleanly.)*

---

## 2. Create a Virtual Environment & Install Dependencies
Check the latest Python 3.x version available on your PythonAnywhere console (e.g. `python3.12` or `python3.11`):

```bash
python3.12 -m venv ~/.virtualenvs/inventra
source ~/.virtualenvs/inventra/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

---

## 3. Configure Production Environment Variables
Create `.env` in `~/inventra/.env` (never commit this file):

```bash
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

Create `~/inventra/.env`:

```ini
DJANGO_SECRET_KEY=<paste-generated-secret-key-here>
DJANGO_DEBUG=False
DJANGO_ALLOWED_HOSTS=<your_username>.pythonanywhere.com
DJANGO_CSRF_TRUSTED_ORIGINS=https://<your_username>.pythonanywhere.com
```

---

## 4. Initialize SQLite Database, Static Files, & Demo Account
```bash
cd ~/inventra
source ~/.virtualenvs/inventra/bin/activate
python manage.py migrate
python manage.py collectstatic --noinput
python manage.py seed_demo
```

*(Optional)* Create a Django admin superuser:
```bash
python manage.py createsuperuser
```

---

## 5. Configure the PythonAnywhere Web App
1. Go to the **Web** tab -> **Add a new web app** -> **Manual configuration** -> choose the same Python version (`Python 3.12`).
2. Under **Virtualenv**, enter:
   ```text
   /home/<your_username>/.virtualenvs/inventra
   ```
3. Under **Code -> WSGI configuration file**, open the file and replace its contents with [deploy/pythonanywhere_wsgi.py](deploy/pythonanywhere_wsgi.py), updating `<your_username>`.
4. Under **Static files**, add a mapping:
   - **URL:** `/static/`
   - **Directory:** `/home/<your_username>/inventra/staticfiles`
5. Click **Reload `<your_username>.pythonanywhere.com`** at the top of the **Web** tab.

---

## 6. Verify Live Deployment
Visit `https://<your_username>.pythonanywhere.com`:
- Sign in with the seeded demo account (`demo` / `InventraDemo123!`) or register a new shop owner account.
- Check the dashboard chart, low-stock alerts bell, recording a sale, and CSV report export.
