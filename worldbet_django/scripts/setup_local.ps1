# Setup rapido (tras rellenar POSTGRES_ADMIN_PASSWORD en .env)
$ErrorActionPreference = "Stop"
Set-Location (Split-Path -Parent $PSScriptRoot)

Write-Host "=== Quiniela - setup ===" -ForegroundColor Cyan

if (-not (Test-Path ".env")) { Copy-Item ".env.example" ".env" }

& ".\.venv\Scripts\pip" install -q -r requirements.txt

& ".\.venv\Scripts\python" manage.py bootstrap_postgres
& ".\.venv\Scripts\python" manage.py seed_matches
& ".\.venv\Scripts\python" manage.py check_db

Write-Host ""
Write-Host "Crear admin: .\.venv\Scripts\python manage.py createsuperuser" -ForegroundColor Yellow
Write-Host "Arrancar:    .\.venv\Scripts\python manage.py runserver" -ForegroundColor Green
Write-Host "Portada:     http://127.0.0.1:8000/portada/" -ForegroundColor Green
