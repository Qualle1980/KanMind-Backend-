# KanMind Backend

KanMind Backend is a learning project developed during my full-stack developer training at Developer Akademie. It provides a REST API for managing boards, tasks and comments with user authentication and permissions.

## Requirements

- Python 3.15
- Django 6.1.3 and Django REST Framework 3.18.3
- SQLite, django-cors-headers and python-dotenv

All Python dependencies are listed in `requirements.txt`.

## Quickstart

1. Clone the repository:

   ```bash
   git clone https://github.com/Qualle1980/KanMind-Backend-.git
   cd KanMind-Backend-
   ```

2. Create and activate a virtual environment (PowerShell):

   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

3. Install dependencies: `python -m pip install -r requirements.txt`
4. Copy the environment template: `Copy-Item .env.template .env`
5. Generate a new secret key and set it as `SECRET_KEY` in `.env`:

   ```bash
   python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
   ```

6. Apply migrations: `python manage.py migrate`
7. Create an admin user (optional): `python manage.py createsuperuser`
8. Start the server: `python manage.py runserver`

## Usage

- API: http://127.0.0.1:8000/api/
- Django admin: http://127.0.0.1:8000/admin/

Register via `POST /api/registration/` or log in via `POST /api/login/`.
Use the returned token to access protected endpoints, for example:

```http
GET /api/boards/
Authorization: Token <token>
```

### Frontend

Open the supplied KanMind frontend separately with Live Server on port 5500.
The allowed frontend origins can be configured through `CORS_ALLOWED_ORIGINS` in `.env`.

For guest login, register a regular user named Guest User using the email and
password specified in `GUEST_LOGIN` in the frontend's `shared/js/config.js`.
The guest account does not need admin permissions.

Keep `.env`, local credentials and `db.sqlite3` out of Git.
