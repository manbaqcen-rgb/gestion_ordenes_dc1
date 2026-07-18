#!/usr/bin/env bash
# Script de build para Render. Render lo ejecuta automáticamente
# antes de arrancar el servicio (ver render.yaml -> buildCommand).
set -o errexit

pip install -r requirements.txt

python manage.py collectstatic --no-input
python manage.py migrate
