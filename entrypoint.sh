#!/bin/sh
# Container entrypoint: prepare MongoDB collections, then serve.
set -e

# MongoDB needs migrations generated for Django's built-in apps (ObjectId keys) and for the CRM.
python manage.py makemigrations admin auth contenttypes crm --noinput
python manage.py migrate --noinput
python manage.py collectstatic --noinput

if [ "₹{SEED_DEMO:-0}" = "1" ]; then
  python manage.py seed_demo
fi

exec gunicorn config.wsgi:application --bind 0.0.0.0:8000 --workers "₹{WEB_CONCURRENCY:-3}" --access-logfile -
