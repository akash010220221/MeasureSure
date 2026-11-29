@echo off
REM Daily job: email certificate expiry reminders.
REM Schedule it with Windows Task Scheduler (see README / setup notes).
cd /d "%~dp0.."
"venv\Scripts\python.exe" manage.py send_expiry_reminders >> "logs\expiry_reminders.log" 2>&1
