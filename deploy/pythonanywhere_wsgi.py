"""
PythonAnywhere WSGI configuration template for Inventra.

Copy these contents into your PythonAnywhere Web tab WSGI configuration file
(typically `/var/www/<username>_pythonanywhere_com_wsgi.py`) and replace
`<your_username>` with your actual PythonAnywhere username.
"""

import os
import sys
from pathlib import Path

from dotenv import load_dotenv

PROJECT_HOME = Path("/home/<your_username>/inventra")

if str(PROJECT_HOME) not in sys.path:
    sys.path.insert(0, str(PROJECT_HOME))

load_dotenv(PROJECT_HOME / ".env")
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

from django.core.wsgi import get_wsgi_application  # noqa: E402

application = get_wsgi_application()
