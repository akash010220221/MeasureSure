# MeasureSure — project context (read this first)

Legal-metrology **online verification system** for weighing & measuring instruments
(India). Applicants apply online → officers review, inspect, record readings →
approved instruments get a QR-verifiable PDF certificate. Setup/deploy steps for
humans are in [README.md](README.md); this file is the working context for
continuing development.

- **Owner / user:** writes in Hinglish (Hindi + English); replies in the same style work well.
- **Dev machine:** Windows 11, PowerShell + Git Bash, Python 3.11 (venv in `Backend/venv`), Node 22, PostgreSQL.
- **Repo:** GitHub `akash010220221/MeasureSure`, branch `main`.

## Stack & layout
- Backend: Django 5.2 + DRF, PostgreSQL, SimpleJWT, reportlab (PDF/QR). Apps:
  `accounts` (users/roles/auth), `instruments`, `applications` (requests, workflow,
  documents, fees), `inspections` (readings, MPE in `metrology.py`), `certificates`
  (PDF, public verify, expiry reminders), `notifications` (emails, i18n, contact form),
  `reports` (analytics + CSV). Business logic lives in `*/services.py`; views stay thin.
- Frontend: React 19 + Vite 8 + Tailwind 4 (`Frontend/src`): `pages/` (applicant),
  `pages/officer/`, `pages/admin/`, `pages/staff/` (analytics), `pages/auth/`,
  `components/`, `constants/`, `context/AuthContext.jsx`, `i18n/`.
- CI: `.github/workflows/ci.yml` — backend tests on Postgres 16 + `makemigrations --check`
  + `check --deploy`; frontend `lint`, `i18n:check`, `build`.

## Run (dev)
```
cd Backend; venv\Scripts\activate; python manage.py runserver     # 127.0.0.1:8000
cd Frontend; npm run dev                                           # http://localhost:5173
```
Open the app at **localhost:5173** (Vite proxies `/api` → Django; required for the
SameSite=Strict refresh cookie). **Restart runserver after editing `Backend/.env`.**
Only run ONE runserver (two were once left running and confused email testing).

Checks: `python manage.py test` (≈129 tests, all passing) · `npm run lint` (0 errors) ·
`npm run i18n:check` · `npm run build`.

## Roles & workflow
- Roles on `User.role`: `applicant` (public registration), `officer`, `admin`.
  `createsuperuser` → role admin + email verified. Admin manages roles in the app
  (*Manage Users*) or Django admin (bulk "Set role" actions).
- Request statuses: `submitted → under_review → inspection_scheduled → approved`;
  `rejected` from any open state (remarks required); `withdrawn` by applicant until the
  inspection is completed. Transition map: `VerificationRequest.ALLOWED_TRANSITIONS`.
- First officer to act is auto-assigned; admins assign/reassign (scheduled inspection
  follows). Only assigned officer or an admin can act.
- Approve requires completed inspection with PASS. PASS requires a **seal number**.
- Fees: `FeeRate` per instrument category (Django admin); no rate = free. Applicant
  submits challan/UTR → officer confirms/rejects (note) → admin may waive (note).
  **Inspection can't be scheduled until fee is paid/waived/not required.**
- Verification type: initial / subsequent (auto) / in-service (officer sets; **MPE ×2**,
  OIML R 76). MPE auto-computed for weighing instruments with class + e.
- Audit: `StatusChange` (also same-status notes for payment, reschedule, type changes),
  `AssignmentChange`. Django admin is read-only for workflow data (status, inspections,
  certificates) so nothing bypasses the audit trail.
- Certificates: issued atomically on approval, number `MS-<year>-<id>`, UUID verify code,
  validity `CERTIFICATE_VALIDITY_MONTHS` (12), frozen `snapshot` JSON. Status valid /
  expired / superseded / revoked. Public verify: by QR UUID, or number **+ serial**
  (anti-enumeration), rate-limited, no private data.
- Expiry reminders: `python manage.py send_expiry_reminders` (daily; Windows
  `Backend/scripts/send_expiry_reminders.bat` via Task Scheduler) — 30/7 days + expired,
  each stage once (`CertificateReminder`).

## Security decisions (keep them)
- Refresh token in **httpOnly, SameSite=Strict cookie** (`ms_refresh`, path `/api/auth/`);
  access token only in memory (`src/api.js`). `localStorage` only holds a non-secret
  `ms_session` hint and the UI language. Refresh rotates + blacklists.
- Email verification required to sign in (existing users were migrated as verified).
  Password reset links: 1 h, single-use; never stored in `EmailLog` (`sensitive=True`).
- Login lockout: 5 wrong passwords / email → 15 min; IP throttles on login, reset,
  resend, contact form, certificate verify. (Cache is LocMem → per process; use Redis in prod.)
- Uploaded documents private (`Backend/media/`, random names, served only via API to
  applicant/staff), PDF/JPG/PNG checked by file signature, 5 MB.
- CSV exports neutralise `= + - @` formula injection. Production settings switch on
  when `DEBUG=False` (HTTPS redirect, HSTS, secure cookies).
- Public pages make **no government/official claims** and show no placeholder contact
  details; org details come from `VITE_*` settings (hidden when empty).

## Notifications & languages
- Emails sent **after commit** (`transaction.on_commit`), never break the workflow,
  logged in `EmailLog` (with backend smtp/console). No SMTP host → console backend
  (printed in runserver terminal). `send_test_email` command. Gmail App Password in `.env`.
- **SMS feature was built and then removed at the user's request** — don't re-add unless asked.
- Hindi: English text is the translation key.
  - Frontend: `const { t } = useT(); t("Sign In")`; constants outside components use
    `msg("…")` and are translated with `t()` where rendered. Dictionary
    `src/i18n/hi.js` (lazy-loaded chunk). `npm run i18n:check` fails on missing keys.
    Applicant/public pages are translated; **officer/admin/analytics pages are English**.
    Never wrap non-text values (roles, input types, classNames) in `t()`.
  - Backend emails: `notifications/i18n.py` `tr(lang, "English", **vars)`, language from
    `User.preferred_language` (set by the site's language switch for signed-in users).
    A test runs the whole workflow in Hindi and fails if any email text lacks Hindi.

## API overview (all under `/api/`)
`auth/` register, login, token/refresh, logout, profile, change-password,
password-reset(+confirm), verify-email(+resend), users (admin), users/counts, officers ·
`instruments/` (+ `<id>/request-verification/`) · `verification-requests/`
(?status, ?assigned, ?search, ?page) + `counts/`, `<id>/` transition, assign, withdraw,
verification-type, payment, payment/review, documents · `documents/<id>/`(download) ·
`inspections/<id>/` readings, reschedule, complete · `certificates/` (+pdf, revoke,
verify) · `reports/` summary, requests.csv, certificates.csv · `contact/`.
List endpoints return a plain array unless `?page=` is given (`config/pagination.py`).

## History (commits on main, newest first)
- `28a994f` Remove SMS notifications · `7373441` Hindi in web app · `56aa926` Hindi emails (+SMS, later removed)
- `d33d4c0` Phase 4: httpOnly cookie, deploy settings, README, CI, legacy-table cleanup
- `5ff0375` Public pages cleanup (no fake stats/official claims), working contact form, Services page
- `93f6379` Phase 3: analytics dashboard, CSV exports, server-side pagination & search
- `955a48e` Fix: `django_admin_log` FK pointed at old `auth_user` (admin saves failed)
- `fa465e8` Phase 2: documents, seal no., verification type, reschedule/withdraw, fees
- `d919cb9` Certificate expiry reminders · `18807ae` Phase 1: email verification, reset, profile, lockout
- `bcbba84`/`eb62759` Email notifications + EmailLog backend column
- `4212ae5` Certificates (PDF, QR, public verify) · `eca0c4a` Manage Users · `013929c` Officer assignment
- `4a58bac` Officer workflow, inspections, MPE, audit trail · `7e09a89` Applicant dashboard
- `ee5ecad` Models moved to proper apps, applicant FK · `0ca29cf` JWT auth, roles, API lock-down
- At the time of writing, local `main` was **3 commits ahead of origin** (Hindi + SMS removal not pushed yet).

## Known gaps / ideas not done yet
- Footer links Privacy Policy / Terms / Disclaimer / Sitemap / Accessibility point to `/` — need real pages.
- Officer/admin pages not translated; server error messages are English only.
- Hindi translations were machine-authored — ask a native speaker to review.
- Ideas discussed: "more documents needed" status + comments thread, validity per
  instrument category, multiple instruments per application, officer calendar /
  area-wise assignment, MPE for fuel dispensers (OIML R 117) etc., online payment
  gateway + receipt, digital signature (DSC) on certificates, background email queue
  (Celery/django-q) + Sentry, 2FA for staff, frontend tests (Vitest/Playwright), Docker.
- Confirm fees, validity periods and MPE rules with the state Legal Metrology department.

## Gotchas
- Windows console can't print Hindi with `print()`; write UTF-8 bytes to `sys.stdout.buffer`.
- Files may have CRLF line endings — string-replace edits must handle `\r\n`.
- ESLint (react-hooks v7) flags setState directly in effects and impure calls in render;
  existing code uses `.then()` callbacks / module-level helpers to satisfy it.
- `createsuperuser` users and Django-admin-created users need **Email verified** ticked to sign in.
- `npm run build` main chunk is close to 500 kB; analytics page and Hindi dictionary are lazy-loaded.
