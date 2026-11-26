# KanMind Backend

A Django REST Framework backend for the KanMind project. This repository
contains the backend only. The provided frontend is maintained separately.

## Requirements

- Python 3.15 (the current development environment)
- A virtual environment
- Dependencies listed in `requirements.txt`

## Local setup

1. Clone the repository and enter the project directory.
2. Create a virtual environment: `python -m venv .venv`.
3. Activate it in PowerShell: `.\.venv\Scripts\Activate.ps1`.
4. Install dependencies: `python -m pip install -r requirements.txt`.
5. Copy `.env.example` to `.env` and set a unique secret key.
   Generate one with:
   `python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"`
6. Apply migrations: `python manage.py migrate`.
7. Create an administrator: `python manage.py createsuperuser`.
8. Start the backend: `python manage.py runserver`.

Admin: http://127.0.0.1:8000/admin/

API base URL: http://127.0.0.1:8000/api/

Serve the supplied frontend using a local HTTP server. Configure its origin
in `CORS_ALLOWED_ORIGINS` if it differs from the default local port 5500.

## Current development status

Registration, login and email lookup are implemented. Board, task and
comment API functionality is still under development.

Authenticated API requests use the header `Authorization: Token <token>`.

## Checks

- `python manage.py check`
- `python manage.py test`

## Local credentials

Keep `.env`, the local SQLite database and any local test credentials out
of Git. Do not reuse development passwords in production.
