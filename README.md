# Hopewell Hospital Management System

Role-based hospital management app: Django REST Framework backend, React (Vite + Bootstrap) frontend, PostgreSQL.

## Features (Phase 1)

- One custom `User` model with 4 roles: **Admin, Doctor, Receptionist, Patient**
- Passwords hashed by Django; never returned by the API
- Login in two steps: password, then a 6-digit **email OTP** (Brevo). Tokens are issued only after the OTP
- **JWT** access + refresh tokens, refresh rotation and logout (token blacklist)
- Forgot password with an emailed reset code
- Role-based permissions on every API endpoint
- Frontend: one API client (`VITE_API_URL`), automatic token refresh, protected routes, a dashboard per role
- Patients book appointments; admin and reception see all patients and appointments

## Run with Docker (one command)

```bash
docker compose up --build
```

| What | URL |
| --- | --- |
| Website | http://localhost:5173 |
| API | http://localhost:8000/api/ |
| Django admin | http://localhost:8000/admin/ |

An admin account is created on first start: `admin@hopewell.local` / `Admin@12345`
(change it with `ADMIN_EMAIL` / `ADMIN_PASSWORD` in a root `.env`).

Without `BREVO_API_KEY`, OTP codes are not emailed: they are printed in the backend logs
(`docker compose logs -f backend`).

## Run without Docker

You need Python 3.12+, Node 20+ and a PostgreSQL database.

```bash
# Backend
cd backend
python -m venv venv
venv\Scripts\activate            # macOS/Linux: source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env              # then set DATABASE_URL
python manage.py migrate
python manage.py createsuperuser  # becomes an Admin
python manage.py runserver

# Frontend (new terminal)
cd frontend
npm install
npm run dev
```

The frontend reads the backend URL from `VITE_API_URL` (`frontend/.env.development` for local,
`frontend/.env.production` for builds).

## Creating staff accounts

Patients register themselves. Doctors and receptionists are created by an admin in
Django admin (`/admin/` → Users → Add user → choose the role).

## API overview

| Method | Endpoint | Who |
| --- | --- | --- |
| POST | `/api/auth/register/` | Anyone (creates a patient, sends OTP) |
| POST | `/api/auth/login/` | Anyone (checks password, sends OTP) |
| POST | `/api/auth/verify-otp/` | Anyone (returns access + refresh tokens) |
| POST | `/api/auth/token/refresh/` | Anyone with a refresh token |
| POST | `/api/auth/logout/` | Signed in |
| GET/PATCH | `/api/auth/me/` | Signed in |
| POST | `/api/auth/password/forgot/` | Anyone |
| POST | `/api/auth/password/reset/` | Anyone with a reset code |
| GET | `/api/patients/` | Admin, Receptionist |
| DELETE | `/api/patients/<id>/` | Admin |
| GET | `/api/appointments/` | Signed in (patients see only their own) |
| POST | `/api/appointments/` | Patient |
| GET | `/api/appointments/options/` | Anyone |

## Tests

```bash
cd backend
python manage.py test
```

## Deployment

- **Backend on Render**: `backend/render.yaml`. Set `DATABASE_URL`, `BREVO_API_KEY` and
  `DEFAULT_FROM_EMAIL` in the Render dashboard.
- **Frontend on Vercel**: root directory `frontend`. `vercel.json` sends every route to `index.html`.

## Roadmap

- **Phase 2:** departments, doctor schedules and slot booking, receptionist panel, prescriptions, billing, admin analytics
- **Phase 3:** search/filters/pagination, rate limiting, audit log, reminder emails (Celery + Redis)
- **Phase 4:** pytest, OpenAPI docs, CI, live demo
