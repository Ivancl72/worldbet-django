# ⚽ WorldBet — Plataforma Web de Quinielas Deportivas

![Django](https://img.shields.io/badge/Django-5.0+-092E20?style=for-the-badge&logo=django&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.12+-3776AB?style=for-the-badge&logo=python&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16+-4169E1?style=for-the-badge&logo=postgresql&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?style=for-the-badge&logo=docker&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-green?style=for-the-badge)

**WorldBet** es una aplicación web interactiva desarrollada en Django para la gestión y participación en quinielas deportivas de torneos de fútbol internacionales. Permite a los usuarios predecir resultados de partidos, calcular puntuaciones automáticamente, jugar a minijuegos de bonus y competir en un ranking general.

---

## 🌟 Características Principales

* **⚽ Gestión de Pronósticos**: Predicción de marcadores para fase de grupos y cuadros de eliminatorias directas.
* **🏆 Cuadro Interactivo (Bracket)**: Visualización dinámica de fases eliminatorias (octavos, cuartos, semifinales y final).
* **🎰 Minijuego de Ruleta**: Sistema integrado de giros diarios para conseguir puntos extra y dinamizar la participación.
* **📊 Ranking en Tiempo Real**: Clasificación general de usuarios actualizada automáticamente mediante un motor interno de puntuación (*Scoring Engine*).
* **🛠️ Panel de Administración**: Gestión completa de partidos, actualización de resultados reales, usuarios y puntos extra.
* **🐳 Entorno Containerizado**: Preparado para desarrollo y producción mediante **Docker** y **Docker Compose**.
* **⚙️ CI/CD Integrado**: Workflows de GitHub Actions para ejecución automática de pruebas y verificación de código.

---

## 🛠️ Tecnologías Utilizadas

* **Backend**: Python 3.12, Django framework.
* **Base de Datos**: PostgreSQL (Producción) / SQLite (Desarrollo).
* **Frontend**: HTML5, CSS3 personalizado, JavaScript vanilla, FontAwesome.
* **Infraestructura**: Docker, Docker Compose, Gunicorn.
* **Automatización**: PowerShell scripts (`setup_local.ps1`, `dev.ps1`), GitHub Actions.

---

## 📁 Estructura del Proyecto

```text
worldbet_prod/
├── config/              # Configuración principal de Django (settings, urls, wsgi)
├── quiniela/            # Aplicación principal de la quiniela
│   ├── management/      # Comandos personalizados de Django (seed_matches, check_db, etc.)
│   ├── migrations/      # Migraciones de base de datos
│   ├── services/        # Lógica de negocio (bracket, scoring, schedule, group_standings)
│   ├── templates/       # Vistas HTML (dashboard, ranking, ruleta, pronósticos)
│   ├── forms.py         # Formularios de validación
│   ├── models.py        # Modelos ORM (Match, Prediction, RouletteResult, etc.)
│   └── views.py         # Controladores / Vistas de la aplicación
├── static/              # Archivos estáticos (CSS, imágenes, vídeo de portada)
├── scripts/             # Scripts auxiliares para entorno local e inicialización de BD
├── .github/workflows/   # Integración continua (CI)
├── docker-compose.yml   # Orquestación de contenedores en producción/dev
├── Dockerfile           # Imagen Docker del backend
├── requirements.txt     # Dependencias de producción
└── manage.py            # CLI de Django
