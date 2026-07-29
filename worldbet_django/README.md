# Quiniela Mundial

Porra del Mundial entre amigos: **Partido Estrella** diario (marcador exacto) y partidos normales (1X2).

## Stack

- **Backend:** Django + **PostgreSQL**
- **Frontend:** Templates + Tailwind (CDN), modo oscuro, móvil primero
- **Portada:** vídeo de presentación (`static/videos/portada.mp4`)
- **Cuentas:** solo el **administrador** crea usuarios (sin registro público)

## Arranque rápido con Docker (recomendado)

```bash
cd c:\Users\Administrador\Desktop\Mundial
docker compose up --build
```

- **Portada:** http://localhost:8000/portada/
- **Login:** http://localhost:8000/login/
- **Admin:** http://localhost:8000/admin/

Crear superusuario (en otra terminal):

```bash
docker compose exec web python manage.py createsuperuser
```

## Arranque local (PostgreSQL en Windows)

### 1. Entorno Python

```powershell
cd c:\Users\Administrador\Desktop\Mundial
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Configurar `.env`

El archivo `.env` ya existe. **Solo tienes que rellenar una línea:**

```env
POSTGRES_ADMIN_PASSWORD=la_contraseña_que_pusiste_al_instalar_PostgreSQL
```

(Es la del usuario `postgres` en pgAdmin, no la de `quiniela`.)

### 3. Crear base de datos y migrar (automático)

```powershell
python manage.py bootstrap_postgres
python manage.py seed_matches
python manage.py createsuperuser
python manage.py runserver
```

O todo junto:

```powershell
.\scripts\setup_local.ps1
```

Comprobar conexión: `python manage.py check_db`

**Alternativa manual:** ejecuta `scripts/init_postgres.sql` en pgAdmin (Query Tool como `postgres`).

## Flujo de la aplicación

1. **Portada** (`/portada/`): vídeo a pantalla completa → botón «Entrar a la quiniela».
2. **Login**: solo usuarios creados por ti en el admin.
3. **Dashboard**: eliges el **día**; cada **partido** va en un **desplegable** (acordeón).
4. **Ranking**: puntos cuando has cargado resultados en el admin.
5. **Admin** → Usuarios: **Añadir usuario** + contraseña. **Partidos**: goles reales.

## Crear cuentas de amigos (solo admin)

1. Entra en http://127.0.0.1:8000/admin/
2. **Usuarios** → **Añadir usuario**
3. Usuario + contraseña (dos veces) → Guardar
4. Opcional: desmarca «Personal de staff» para que no entren al admin

## Vídeo de portada

El archivo está en `static/videos/portada.mp4` (copiado desde tu `Downloads`).

Para sustituirlo:

```bash
copy "C:\Users\Administrador\Downloads\videorecortado.mp4" static\videos\portada.mp4
```

## Puntuación

| Tipo | Acierto | Puntos |
|------|---------|--------|
| Normal (1X2) | Signo | 1 |
| Estrella | Marcador exacto | 3 |
| Estrella | Solo signo | 1 |
| Cualquiera | Fallo | 0 |

## Tests

Con Postgres en marcha (`docker compose up -d db`):

```bash
python manage.py test quiniela
```

## Despliegue en Linux

- Usa `docker compose` con el servicio `db` o un Postgres gestionado.
- Define `DJANGO_SECRET_KEY`, `DJANGO_DEBUG=False`, `DJANGO_ALLOWED_HOSTS=tu-dominio.com`.
- `python manage.py collectstatic` si sirves estáticos con nginx.
- Gunicorn/uWSGI detrás de nginx recomendado en producción.

## Estructura

```
config/settings.py     # PostgreSQL por variables POSTGRES_*
quiniela/
  management/commands/seed_matches.py
static/videos/portada.mp4
docker-compose.yml
```
