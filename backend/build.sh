#!/usr/bin/env bash
# Render runs this on every deploy.
set -o errexit

pip install -r requirements.txt
python manage.py collectstatic --no-input
python manage.py migrate --no-input

# First admin user, made once from the DJANGO_SUPERUSER_* settings on Render.
if [ -n "${DJANGO_SUPERUSER_USERNAME:-}" ] && [ -n "${DJANGO_SUPERUSER_PASSWORD:-}" ]; then
  DJANGO_SUPERUSER_EMAIL="${DJANGO_SUPERUSER_EMAIL:-}" python manage.py createsuperuser --no-input 2>/dev/null \
    && echo "Admin user created." || echo "Admin user already exists."
fi
