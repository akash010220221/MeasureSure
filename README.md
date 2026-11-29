# MeasureSure — Online Verification System

A web portal for the legal-metrology verification of weighing and measuring
instruments: applicants apply online, verification officers inspect and record
test readings, and approved instruments get a QR-verifiable PDF certificate.

**Stack:** Django 5.2 + Django REST Framework (Python 3.11) · PostgreSQL ·
React 19 + Vite + Tailwind CSS 4 (Node 22) · JWT auth (refresh token in an
httpOnly cookie).

---

## Features

| Area | What it does |
|---|---|
| Accounts | Email login, email verification, forgot / change password, profile; roles **Applicant**, **Verification Officer**, **Administrator**; login lockout after 5 wrong passwords |
| Applications | Register an instrument (category, accuracy class, Max / Min / e), apply, upload documents (PDF/JPG/PNG), pay the fee (challan / UTR), track status, withdraw |
| Officer workflow | Officer Desk queue, Submitted → Under Review → Inspection Scheduled → Approved / Rejected; admin assigns officers; full audit trail |
| Inspection | Schedule / reschedule, record readings, **MPE calculated automatically** for weighing instruments (OIML R 76; ×2 for in-service inspection), PASS/FAIL, seal number |
| Certificates | Issued on approval, PDF with QR code, public verification page, revoke, expiry reminders by email (30 and 7 days before, and after expiry) |
| Fees | Fee per instrument category (set in Django admin); inspection can't be scheduled until the fee is confirmed or waived |
| Notifications | Email at every status change, assignment, reschedule, payment decision; **SMS** for the important ones (opt-in, Fast2SMS or Twilio); logs of every email and SMS in Django admin |
| Languages | **English and Hindi** — switch in the top bar; applicant and public pages, emails and SMS follow the user's language (officer/admin pages are English) |
| Reports | Analytics dashboard (KPIs, monthly trend, officer workload, expiring certificates) and CSV exports for Excel |

## Project layout

```
Backend/                 Django project
  config/                settings, URLs, pagination
  accounts/              users, roles, auth (JWT + cookie), profile
  instruments/           instruments
  applications/          verification requests, workflow, documents, fees
  inspections/           inspections, readings, MPE (metrology.py)
  certificates/          certificates, PDF, public verification, expiry reminders
  notifications/         emails, email log, contact form
  reports/               analytics and CSV exports
  scripts/               Windows Task Scheduler script for the daily job
Frontend/                React app (Vite)
  src/pages/             pages (applicant, officer/, admin/, staff/, auth/)
  src/components/        shared UI
.github/workflows/ci.yml tests, lint and build on every push
```

---

## Local setup (Windows)

### 1. Prerequisites
- Python 3.11, Node.js 22, PostgreSQL 14+ (with `psql` or pgAdmin)

### 2. Database
Create an empty database, e.g. in `psql`:
```sql
CREATE DATABASE verification_db;
```

### 3. Backend
```powershell
cd Backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env          # then edit .env (see below)
python manage.py migrate
python manage.py createsuperuser   # becomes an Administrator in the app too
python manage.py runserver         # http://127.0.0.1:8000
```

At minimum set these in `Backend/.env`:

| Key | Example |
|---|---|
| `SECRET_KEY` | a long random string (`python -c "import secrets; print(secrets.token_urlsafe(50))"`) |
| `DEBUG` | `True` for development |
| `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT` | your PostgreSQL details |

Optional but recommended — **email** (without it, emails are printed in the
`runserver` terminal instead of being sent):

| Key | Gmail example |
|---|---|
| `EMAIL_HOST` / `EMAIL_PORT` / `EMAIL_USE_TLS` | `smtp.gmail.com` / `587` / `True` |
| `EMAIL_HOST_USER` | `you@gmail.com` |
| `EMAIL_HOST_PASSWORD` | a Google **App Password** (Google Account → Security → 2-Step Verification → App passwords) |
| `DEFAULT_FROM_EMAIL` | `MeasureSure <you@gmail.com>` |
| `SUPPORT_EMAIL` | where contact-form messages go |

Check it with `python manage.py send_test_email you@example.com`.

Optional — **SMS** (users opt in on their profile; without a provider, SMS are printed in the
`runserver` terminal): set `SMS_BACKEND=fast2sms` with `FAST2SMS_API_KEY` (India) or
`SMS_BACKEND=twilio` with the `TWILIO_*` keys, then `python manage.py send_test_sms 98765 43210`.
Indian commercial SMS need TRAI DLT registration of the sender ID and message templates
(the texts are in `Backend/notifications/i18n.py`).
Every other setting (certificate validity, reminder days, upload limits, rate
limits, payment instructions…) is listed with comments in
[Backend/.env.example](Backend/.env.example). **Restart `runserver` after
changing `.env`.**

### 4. Frontend
```powershell
cd Frontend
npm install
npm run dev                      # http://localhost:5173
```
The dev server forwards `/api` to Django at `127.0.0.1:8000`, so open the app
at **http://localhost:5173** and keep `runserver` running. Organisation details
for the header / footer / contact page (helpline, email, address) are optional
`VITE_*` settings in `Frontend/.env.local` — see
[Frontend/.env.example](Frontend/.env.example).

### 5. First-time configuration
1. Sign in to **Django admin** (http://127.0.0.1:8000/admin/) with the superuser.
2. **Users** → set officers' **Role** to *Verification Officer* (or use
   *Manage Users* in the app as an administrator).
3. **Applications → Fee rates** → add a fee per instrument category (categories
   without a rate are free).
4. Users created in Django admin must have **Email verified** ticked to sign in.

### 6. Daily job: certificate expiry reminders
```powershell
python manage.py send_expiry_reminders --dry-run   # preview
python manage.py send_expiry_reminders             # send
```
Schedule it once a day (Windows):
```powershell
schtasks /Create /SC DAILY /ST 09:00 /TN "MeasureSure Expiry Reminders" /TR "\"<full path>\Backend\scripts\send_expiry_reminders.bat\""
```
Output goes to `Backend\logs\expiry_reminders.log`. On Linux use cron.

---

## Running the checks

```powershell
cd Backend;  venv\Scripts\activate;  python manage.py test      # backend tests
cd Frontend; npm run lint;  npm run i18n:check;  npm run build   # frontend
```
GitHub Actions runs all of these on every push and pull request.

## Useful management commands

| Command | Purpose |
|---|---|
| `send_test_email <address>` | check SMTP settings |
| `send_test_sms <mobile> [--hindi]` | check SMS settings |
| `send_expiry_reminders [--dry-run] [--today YYYY-MM-DD]` | daily expiry reminders |
| `issue_missing_certificates` | issue certificates for requests approved before certificates existed |

---

## Deploying to a server

Serve the built React app and the Django API **from the same domain** (for
example nginx serving `Frontend/dist/` and proxying `/api/` and `/admin/` to
Django). The login cookie is `SameSite=Strict` and only works same-site.

Checklist:
1. `.env`: `DEBUG=False`, a **new** `SECRET_KEY`, `ALLOWED_HOSTS=your.domain`,
   `CSRF_TRUSTED_ORIGINS=https://your.domain`, `FRONTEND_URL=https://your.domain`
   (used in emails and certificate QR codes), real database and SMTP credentials.
2. Behind a reverse proxy that terminates HTTPS, set `BEHIND_HTTPS_PROXY=True`.
   HSTS defaults to one year — start with `SECURE_HSTS_SECONDS=3600` until HTTPS
   is confirmed working.
3. `python manage.py migrate` and `python manage.py collectstatic`; serve
   `Backend/staticfiles/` at `/static/`.
4. Run Django with a production server (e.g. `gunicorn config.wsgi` on Linux,
   `waitress-serve config.wsgi:application` on Windows) — not `runserver`.
5. `npm run build` and serve `Frontend/dist/` (send unknown paths to
   `index.html` so client-side routes work).
6. Use a shared cache (e.g. Redis) when running several Django processes, so
   login lockouts and rate limits are counted across all of them.
7. Back up the database **and** `Backend/media/` (uploaded documents).
8. Schedule `send_expiry_reminders` daily.
9. `python manage.py check --deploy` should report no problems except the
   optional HSTS-preload note.

## Security notes
- The refresh token is an httpOnly, SameSite=Strict cookie; the access token
  (30 min) is kept only in memory.
- Uploaded documents are private: stored under `Backend/media/` with random
  names and downloadable only through the API by the applicant or staff.
- Password-reset and verification links are never stored in the email log.
- CSV exports neutralise spreadsheet formulas in user-entered text.

## Notes on metrology rules
MPE bands follow OIML R 76-1 (non-automatic weighing instruments): 0.5e / 1e /
1.5e by load band and accuracy class; in-service inspection allows twice that.
Certificate validity defaults to 12 months (`CERTIFICATE_VALIDITY_MONTHS`).
Check both against the rules that apply in your state before going live.

## Adding or changing text (Hindi)
UI text is written in English inside `t("…")` (or `msg("…")` for constants outside
components); the Hindi goes in [Frontend/src/i18n/hi.js](Frontend/src/i18n/hi.js) under
the same English key. `npm run i18n:check` (also in CI) lists anything untranslated.
Email and SMS texts work the same way in [Backend/notifications/i18n.py](Backend/notifications/i18n.py).
