# Dockerfile opcional: el proyecto YA NO lo necesita para desplegar en
# Render (ver render.yaml, que usa env: python nativo), porque el PDF
# institucional se genera con ReportLab (Python puro). Se deja este
# Dockerfile por si en algún momento prefieres desplegar en un entorno
# 100% contenedorizado (otro proveedor, Kubernetes, etc.).
FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

RUN python manage.py collectstatic --no-input

EXPOSE 8000
CMD ["sh", "-c", "python manage.py migrate --no-input && gunicorn gestion_ordenes.wsgi:application --bind 0.0.0.0:${PORT:-8000}"]
