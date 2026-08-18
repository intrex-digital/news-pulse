#!/bin/sh
set -e

echo "Waiting for PostgreSQL to be available..."
until nc -z "${DB_HOST:-db}" "${DB_PORT:-5432}"; do
  sleep 0.5
done
echo "PostgreSQL is up."

python manage.py migrate --noinput
python manage.py collectstatic --noinput

if [ "${CREATE_SUPERUSER:-0}" = "1" ]; then
  python manage.py createsuperuser --noinput \
    --username "${DJANGO_SUPERUSER_USERNAME:-admin}" \
    --email "${DJANGO_SUPERUSER_EMAIL:-admin@news-pulse.local}" || true
fi

python manage.py seed_groups

if [ "${RUN_SERVER:-gunicorn}" = "runserver" ]; then
  exec python manage.py runserver 0.0.0.0:8000
else
  exec gunicorn news_pulse.wsgi:application --bind 0.0.0.0:8000 --workers 3
fi
