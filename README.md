# Hopewell Hospital Management System

[![CI](https://github.com/Nitinpatel2532/HMS/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/Nitinpatel2532/HMS/actions/workflows/ci.yml)

Role-based hospital management app: Django REST Framework backend, React (Vite + Bootstrap) frontend, PostgreSQL.

- Live site: https://hopewell-hospital-management-system.vercel.app (try the one-click demo on the login page)
- API docs: https://hopewell-hospital-management-system.onrender.com/api/docs/ (also `/api/redoc/`, and the OpenAPI schema at `/api/schema/`)

## Screenshots

All screenshots use the live demo's sample data (no real patients).

![Home page with live counts, specialities and doctors](docs/screenshots/home.jpg)

| | |
| --- | --- |
| **Admin analytics**: revenue, visits, busiest departments, top doctors | **Doctor's visit page**: vitals, diagnosis, medicines, earlier visits, prescription PDF |
| ![Admin analytics](docs/screenshots/admin-analytics.jpg) | ![Doctor visit page](docs/screenshots/doctor-visit.jpg) |
| **Reception billing**: daily totals, paid / unpaid bills, receipts | **Patient portal**: upcoming visits, history, prescriptions |
| ![Reception billing](docs/screenshots/reception-billing.jpg) | ![Patient dashboard](docs/screenshots/patient-dashboard.jpg) |
| **Sign in**: email + OTP, or one click into the demo as any role | **API docs** at `/api/docs/` (Swagger UI) |
| ![Login with demo buttons](docs/screenshots/login-demo.jpg) | ![API docs](docs/screenshots/api-docs.jpg) |

<p align="center"><img src="docs/screenshots/mobile-home.jpg" alt="Home page on a phone" width="300"></p>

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
- **Reception desk**: register walk-in patients (no password needed) and book for any patient;
  desk bookings are confirmed straight away
- **Consultations**: the doctor records vitals, symptoms, diagnosis, medicines, advice and a
  follow-up date, with the patient's earlier visits alongside. Patients see the notes once the
  visit is completed; reception never sees medical notes
- **Prescription PDF** for every completed visit, downloadable by the patient, doctor and admin
- **Billing**: reception bills a visit (consultation fee pre-filled) or any other charge, adds
  discounts, takes payment (cash / UPI / card) and prints a receipt PDF. Paid bills are locked,
  and a paid visit can no longer be cancelled. Patients see and download their bills
- **Lab reports**: PDF / JPG / PNG up to 5 MB, stored in the database (Render's free disk is
  wiped on every deploy). Reception files reports but cannot open them; the patient, their
  doctors and admins can
- **Analytics** for the admin: revenue, appointments, busiest departments, top doctors and
  payment methods over 7 days to a year
- **Search and pages**: patients, appointments, bills and the activity log are searched and
  paged on the server, so lists stay fast as data grows
- **Rate limits** on sign-in, OTP, registration and password reset, per IP and per email
  address (counters in a database table, shared by every server worker)
- **Activity log** for the admin: sign-ins (and failed ones), bookings, status changes, visit
  notes, bills and payments, lab reports, doctor and department changes
- **Live demo**: one-click sign-in as admin, doctor, receptionist or patient from the login
  page (no password or OTP). It opens on about two months of sample visits, prescriptions,
  bills and lab reports, rebuilt automatically on the first demo sign-in of each day. Demo
  accounts see demo patients only, cannot delete anything or change departments and real
  doctors, and no email is sent to demo patients. Set `DEMO_MODE=False` to turn it off
- **Emails to patients** when an appointment is booked, confirmed or cancelled, and a reminder
  the day before (sent once a day by a GitHub Actions schedule, see below)

## Run with Docker (one command)

```bash
docker compose up --build
```

| What | URL |
| --- | --- |
| Website | http://localhost:5173 |
| API | http://localhost:8000/api/ |
| Django admin | http://localhost:8000/admin/ |
| API docs (Swagger UI) | http://localhost:8000/api/docs/ |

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
# On a host: set DJANGO_SUPERUSER_EMAIL / DJANGO_SUPERUSER_PASSWORD and run
# `python manage.py ensure_admin` after migrate; it creates the admin or resets its password.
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

`python manage.py reset_demo` builds (or rebuilds) the live-demo data at once. Without it,
the first click on a demo button does the same.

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
| POST | `/api/appointments/` | Patient; reception/admin also send `patient` (`doctor`, `date`, `start_time`, `reason`) |
| POST | `/api/appointments/<id>/status/` | Depends on role and current status |
| GET/PUT | `/api/appointments/<id>/consultation/` | Read: admin, the visit's doctor, the patient once completed. Write: the visit's doctor (`"complete": true` also completes the visit) |
| GET | `/api/appointments/<id>/history/` | The visit's doctor or admin: the patient's earlier visits |
| GET | `/api/appointments/<id>/prescription/` | PDF, same readers as the consultation |
| POST | `/api/patients/` | Admin, Receptionist (walk-in patient) |
| GET/POST/PATCH | `/api/invoices/` | Admin, Receptionist (patients: read their own) |
| POST | `/api/invoices/<id>/pay/` · `/cancel/` | Admin, Receptionist |
| GET | `/api/invoices/<id>/pdf/` | Staff, or the bill's patient |
| GET/POST | `/api/lab-reports/?patient=<id>` | Patient (own), their doctors, admin, reception (multipart upload) |
| GET | `/api/lab-reports/<id>/file/` | Patient, their doctors, admin |
| GET | `/api/analytics/?days=7\|30\|90\|365` | Admin |
| GET | `/api/invoices/summary/` | Admin, Receptionist: totals for the same filters as the list |
| GET | `/api/audit-log/?group=&search=&date_from=&date_to=&page=` | Admin |
| GET | `/api/demo/` | Anyone: whether the live demo is on |
| POST | `/api/demo/login/` (`role`: admin, doctor, reception, patient) | Anyone, when the demo is on |
| POST | `/api/internal/send-reminders/` | The scheduler, with header `X-Cron-Secret` |

Lists of patients, appointments and bills accept `?search=`, and return pages
(`{count, next, previous, results}`) when `?page=` is given (`page_size` up to 100).

## Tests

```bash
cd backend
python manage.py test
```

## Deployment

- **Backend on Render**: `backend/render.yaml`. Set `DATABASE_URL`, `BREVO_API_KEY` and
  `DEFAULT_FROM_EMAIL` in the Render dashboard.
- **Frontend on Vercel**: root directory `frontend`. `vercel.json` sends every route to `index.html`.
- **Appointment reminders**: `.github/workflows/reminders.yml` runs every day at 18:00 India
  time and calls `/api/internal/send-reminders/`. Set the same random `CRON_SECRET` on Render
  and as a GitHub Actions secret, plus a `BACKEND_URL` secret. Without them the workflow skips.
  `python manage.py send_reminders` does the same by hand.

## Roadmap

- **Phase 2 (done):** departments, doctor schedules, slot booking, reception desk, prescriptions, billing, lab reports, admin analytics
- **Phase 3 (done):** search, filters and pages, rate limiting, activity log, appointment emails and reminders
- **Phase 4:** pytest, OpenAPI docs, CI, live demo
