"""
Crea usuario y base de datos quiniela usando el superusuario postgres.

En .env añade la contraseña que pusiste al instalar PostgreSQL:

    POSTGRES_ADMIN_USER=postgres
    POSTGRES_ADMIN_PASSWORD=tu_contraseña

Uso: python manage.py bootstrap_postgres
"""

import os

import psycopg
from django.core.management import call_command
from django.core.management.base import BaseCommand
from psycopg import sql


class Command(BaseCommand):
    help = "Crea rol y base de datos quiniela (requiere POSTGRES_ADMIN_PASSWORD en .env)."

    def handle(self, *args, **options):
        admin_user = os.environ.get("POSTGRES_ADMIN_USER", "postgres")
        admin_password = os.environ.get("POSTGRES_ADMIN_PASSWORD", "")
        db_name = os.environ.get("POSTGRES_DB", "quiniela")
        app_user = os.environ.get("POSTGRES_USER", "quiniela")
        app_password = os.environ.get("POSTGRES_PASSWORD", "quiniela")
        host = os.environ.get("POSTGRES_HOST", "localhost")
        port = os.environ.get("POSTGRES_PORT", "5432")

        if not admin_password:
            self.stdout.write(
                self.style.ERROR(
                    "Falta POSTGRES_ADMIN_PASSWORD en .env "
                    "(contraseña del usuario postgres al instalar PostgreSQL)."
                )
            )
            raise SystemExit(1)

        self.stdout.write(f"Conectando como {admin_user} para crear {app_user}/{db_name}...")

        conn_str = (
            f"host={host} port={port} dbname=postgres user={admin_user} "
            f"password={admin_password}"
        )

        try:
            with psycopg.connect(conn_str, autocommit=True) as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        "SELECT 1 FROM pg_roles WHERE rolname = %s", (app_user,)
                    )
                    if cur.fetchone():
                        cur.execute(
                            sql.SQL("ALTER ROLE {} WITH LOGIN PASSWORD {}").format(
                                sql.Identifier(app_user),
                                sql.Literal(app_password),
                            )
                        )
                        self.stdout.write(f"Usuario '{app_user}' actualizado.")
                    else:
                        cur.execute(
                            sql.SQL("CREATE ROLE {} LOGIN PASSWORD {}").format(
                                sql.Identifier(app_user),
                                sql.Literal(app_password),
                            )
                        )
                        self.stdout.write(self.style.SUCCESS(f"Usuario '{app_user}' creado."))

                    cur.execute(
                        "SELECT 1 FROM pg_database WHERE datname = %s", (db_name,)
                    )
                    if cur.fetchone():
                        self.stdout.write(f"Base de datos '{db_name}' ya existe.")
                    else:
                        cur.execute(
                            sql.SQL("CREATE DATABASE {} OWNER {}").format(
                                sql.Identifier(db_name),
                                sql.Identifier(app_user),
                            )
                        )
                        self.stdout.write(
                            self.style.SUCCESS(f"Base de datos '{db_name}' creada.")
                        )
        except Exception as e:
            self.stdout.write(self.style.ERROR(f"Error: {e!s}"))
            self.stdout.write(
                "Revisa POSTGRES_ADMIN_PASSWORD en .env o ejecuta scripts/init_postgres.sql en pgAdmin."
            )
            raise SystemExit(1) from e

        self.stdout.write("Ejecutando migrate...")
        call_command("migrate", interactive=False, verbosity=1)
        self.stdout.write(self.style.SUCCESS("Listo. Ejecuta: python manage.py seed_matches"))
