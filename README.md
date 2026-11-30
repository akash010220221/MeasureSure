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
| Accounts | Registration verified with a 6-digit emailed code (OTP), email + password login, forgot password with an emailed code, change password, profile; roles **Applicant**, **Verification Officer**, **Administrator**; login lockout after 5 wrong passwords |
| Applications | Register an instrument (category, accuracy class, Max / Min / e), apply, upload documents (PDF/JPG/PNG), pay the fee (challan / UTR), track status, withdraw |
| Officer workflow | Officer Desk queue, Submitted → Under Review → Inspection Scheduled → Approved / Rejected; admin assigns officers; full audit trail |
| Inspection | Schedule / reschedule, record readings, **MPE calculated automatically** for weighing instruments (OIML R 76; ×2 for in-service inspection), PASS/FAIL, seal number |
| Certificates | Issued on approval, PDF with QR code, public verification page, revoke, expiry reminders by email (30 and 7 days before, and after expiry) |
| Fees | Fee per instrument category (set in Django admin); inspection can't be scheduled until the fee is confirmed or waived |
| Notifications | Email at every status change, assignment, reschedule, payment decision; log of every email in Django admin |
| Languages | **English and Hindi** — switch in the top bar; applicant and public pages and emails follow the user's language (officer/admin pages are English) |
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

## Quick start with Docker

Runs the whole stack — PostgreSQL, Django (gunicorn), nginx serving the React app,
and the daily certificate-expiry reminder job — with one command. Needs Docker
Desktop (or Docker Engine + Compose v2).

```
cp .env.docker.example .env        # Windows PowerShell: copy .env.docker.example .env
# edit .env: set SECRET_KEY, POSTGRES_PASSWORD and (optionally) DJANGO_SUPERUSER_EMAIL / _PASSWORD
docker compose up -d --build
```

| What | URL |
|---|---|
| Website | http://localhost:8080 |
| Django admin | http://localhost:8080/admin/ |
| API | http://localhost:8080/api/ |

Everything is served from one port: nginx forwards `/api/` and `/admin/` to Django,
so the app and the API share one origin (required by the SameSite=Strict refresh
cookie). The backend's port 8000 is not published. Change the port with `APP_PORT`
and keep `PUBLIC_URL` in sync.

**Admin account.** Use a real email address (Forgot Password sends its code there).
If `DJANGO_SUPERUSER_EMAIL` and `DJANGO_SUPERUSER_PASSWORD` are set
in `.env`, that admin is created on start-up (once). Otherwise:
`docker compose exec backend python manage.py createsuperuser`

Useful commands:

```
docker compose logs -f backend                      # app log (emails print here when EMAIL_HOST is empty)
docker compose exec backend python manage.py <cmd>  # any management command
docker compose up -d --build                        # rebuild after code or VITE_* changes
docker compose down                                 # stop (data is kept)
docker compose down -v                              # stop AND delete the database + uploads
```

Data lives in the named volumes `pgdata` (database) and `media` (uploaded documents).
The Docker database is separate from your local PostgreSQL; to move existing data
across, `pg_dump` it locally and restore with
`docker compose exec -T db psql -U measuresure measuresure < dump.sql`.

Notes: the stack runs with `DEBUG=False` over plain HTTP, which browsers accept for
`localhost`. To expose it on a network or the internet, put it behind HTTPS and set
the HTTPS block in `.env` (`SECURE_SSL_REDIRECT`, `JWT_COOKIE_SECURE`,
`BEHIND_HTTPS_PROXY`, `SECURE_HSTS_SECONDS`), plus `ALLOWED_HOSTS` and `PUBLIC_URL`.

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
- One-time codes and old-style reset / verification links are never stored in the email log.
- **One-time codes (OTP)** are emailed in two places:
  - *Registration* - a 6-digit code verifies the address and signs the user in.
    After that, signing in needs only the password. (Someone who never entered the
    code is asked for a fresh one at their next sign-in.)
  - *Forgot password* - a code (instead of a link) lets the user set a new password;
    the answer is the same whether or not the email has an account.
  - Optional: `LOGIN_OTP_ENABLED=True` also asks for a code at every sign-in.

  Codes are stored only as an HMAC, expire after 10 minutes, allow 5 wrong guesses,
  can be re-sent after 60 seconds and work once; the endpoints are rate-limited per
  IP. Settings: `OTP_TTL_SECONDS`, `OTP_MAX_ATTEMPTS`, `OTP_RESEND_COOLDOWN_SECONDS`,
  `OTP_MAX_SENDS`, `OTP_RESET_MAX_PER_HOUR`. The Django admin (`/admin/`) keeps its
  own password-only login.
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
Email texts work the same way in [Backend/notifications/i18n.py](Backend/notifications/i18n.py).
