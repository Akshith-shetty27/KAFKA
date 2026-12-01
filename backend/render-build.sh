#!/usr/bin/env bash
# Render build step (free plan): install, collect static files, set up the database and
# load the question bank. Runs on every deploy; every step is safe to repeat.
set -o errexit

pip install -r requirements.txt
python manage.py collectstatic --no-input
python manage.py migrate --no-input
python manage.py seed_content
