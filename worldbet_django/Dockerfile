# Dockerfile de producción recomendado
FROM python:3.14-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONFAULTHANDLER=1 \
    PIP_NO_CACHE_DIR=1 \
    POETRY_VIRTUALENVS_CREATE=false

WORKDIR /app

# Dependencias del sistema necesarias para psycopg y compilación
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    gcc \
    libpq-dev \
    curl \
 && rm -rf /var/lib/apt/lists/*

# Copiar requirements y escribir dependencias
COPY requirements.txt ./

RUN python -m pip install --upgrade pip setuptools wheel \
 && pip install -r requirements.txt

# Copiar el proyecto
COPY . /app

# Opcional: recolectar estáticos en la imagen
RUN python manage.py collectstatic --noinput

# Puerto expuesto por la app
EXPOSE 8000

# Ejecutar Gunicorn en vez de runserver
CMD ["gunicorn", "config.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "3", "--log-level", "info"]
