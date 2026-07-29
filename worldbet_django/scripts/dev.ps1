# Arranque local con PostgreSQL (ajusta credenciales si hace falta)
$env:POSTGRES_HOST = "localhost"
$env:POSTGRES_PORT = "5432"
$env:POSTGRES_DB = "quiniela"
$env:POSTGRES_USER = "quiniela"
$env:POSTGRES_PASSWORD = "quiniela"
$env:DJANGO_DEBUG = "True"

Set-Location $PSScriptRoot\..

Write-Host "Migrando..."
.\.venv\Scripts\python manage.py migrate

Write-Host "Servidor en http://127.0.0.1:8000/portada/"
.\.venv\Scripts\python manage.py runserver
