#!/bin/sh
set -e

# Миграции уже находятся в проекте и применяются при запуске контейнера.
python manage.py migrate --noinput
python manage.py collectstatic --noinput

exec "$@"
