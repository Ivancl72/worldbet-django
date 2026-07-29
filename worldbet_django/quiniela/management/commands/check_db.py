"""Comprueba conexión a PostgreSQL. Uso: python manage.py check_db"""

from django.core.management.base import BaseCommand
from django.db import connection


class Command(BaseCommand):
    help = "Verifica que Django puede conectar a PostgreSQL."

    def handle(self, *args, **options):
        db = connection.settings_dict
        self.stdout.write(
            f"Conectando a {db['USER']}@{db['HOST']}:{db['PORT']}/{db['NAME']} ..."
        )
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT version();")
                version = cursor.fetchone()[0]
            self.stdout.write(self.style.SUCCESS(f"Conexión OK\n{version}"))
        except Exception as e:
            self.stdout.write(self.style.ERROR(f"Error: {e!s}"))
            self.stdout.write(
                "\nSolución: ejecuta scripts\\init_postgres.sql en pgAdmin "
                "(como usuario postgres) o ajusta .env con tus credenciales."
            )
            raise SystemExit(1) from e
