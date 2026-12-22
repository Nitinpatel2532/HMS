# Hopewell Hospital Management System

Role-based hospital management app: Django REST Framework backend, React (Vite + Bootstrap) frontend, PostgreSQL.

## Features

- One custom `User` model with 4 roles: **Admin, Doctor, Receptionist, Patient**
- Passwords hashed by Django; never returned by the API
- Login in two steps: password, then a 6-digit **email OTP** (Brevo). Tokens are issued only after the OTP
- **JWT** access + refresh tokens, refresh rotation and logout (token blacklist)
- Forgot password with an emailed reset code
- Role-based permissions on every API endpoint
- Frontend: one API client (`VITE_API_URL`), automatic token refresh, protected routes, a dashboard per role
- **Departments** managed by the admin (21 seeded, add / rename / deactivate)
- **Doctors**: profile (department, qualification, experience, fee), weekly working hours and visit length
- **Slot booking**: department → doctor → date → free slot. A slot can be held by only one
  active appointment (database constraint), so double booking is impossible
- **Status flow**: booked → confirmed → completed, or cancelled, with rules per role
  (patients cancel their own future visits, reception confirms, doctors complete)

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

Patients register themselves. Admins add doctors from **Dashboard → Doctors** (leave the
password empty and the doctor sets one with "Forgot password"). Receptionists are created
in Django admin (`/admin/` → Users → Add user → role Receptionist).

### Demo data

```bash
python manage.py seed_demo --email you@gmail.com
```

Creates 4 doctors with weekly hours and a receptionist. Their emails are aliases of yours
(`you+dr-mehra@gmail.com`, `you+reception@gmail.com`, ...), so OTP codes reach your inbox.
Default password: `Demo@12345`.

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
| GET | `/api/departments/` | Anyone (admins also see inactive) |
| POST/PATCH/DELETE | `/api/departments/<id>/` | Admin |
| GET | `/api/doctors/?department=<id>` | Anyone |
| POST/PATCH | `/api/doctors/<id>/` | Admin |
| GET | `/api/doctors/me/` | Doctor |
| GET/PUT | `/api/doctors/<id>/schedule/` | Admin, or the doctor themself |
| GET | `/api/doctors/<id>/slots/?date=YYYY-MM-DD` | Anyone |
| GET | `/api/appointments/?scope=today\|upcoming\|past&status=&doctor=` | Signed in (patients: own, doctors: theirs) |
| POST | `/api/appointments/` | Patient (`doctor`, `date`, `start_time`, `reason`) |
| POST | `/api/appointments/<id>/status/` | Depends on role and current status |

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

- **Phase 2 (in progress):** ~~departments, doctor schedules and slot booking~~ done; next: receptionist panel, prescriptions, patient portal, billing, admin analytics
- **Phase 3:** search/filters/pagination, rate limiting, audit log, reminder emails (Celery + Redis)
- **Phase 4:** pytest, OpenAPI docs, CI, live demo
