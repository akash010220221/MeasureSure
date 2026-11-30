#!/bin/sh
# Prepares the database and static files, then runs the container's command.
# Set SKIP_MIGRATE=1 for helper containers (e.g. the reminders job) so only the
# main backend container applies migrations.
set -e

if [ "${SKIP_MIGRATE:-0}" != "1" ]; then
  echo "Applying database migrations…"
  python manage.py migrate --noinput

  echo "Collecting static files…"
  python manage.py collectstatic --noinput --verbosity 0

  # Optional first admin account (only created if that email doesn't exist yet)
  if [ -n "${DJANGO_SUPERUSER_EMAIL:-}" ] && [ -n "${DJANGO_SUPERUSER_PASSWORD:-}" ]; then
    python manage.py shell -c "
import os
from django.contrib.auth import get_user_model
from django.core.management import call_command
email = os.environ['DJANGO_SUPERUSER_EMAIL']
if get_user_model().objects.filter(email=email).exists():
    print('Admin account already exists:', email)
else:
    os.environ.setdefault('DJANGO_SUPERUSER_USERNAME', email.split('@')[0])
    os.environ.setdefault('DJANGO_SUPERUSER_FIRST_NAME', 'Admin')
    os.environ.setdefault('DJANGO_SUPERUSER_LAST_NAME', 'User')
    call_command('createsuperuser', interactive=False, email=email)
    print('Created admin account:', email)
"
  fi
fi

exec "$@"
