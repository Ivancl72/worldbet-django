"""
Carga el calendario del Mundial en la base de datos.
Marca el primer partido de cada fecha como Partido Estrella (es_resultado_exacto=True).

Uso: python manage.py seed_matches
     python manage.py seed_matches --clear
"""

from datetime import datetime, time

from django.core.management.base import BaseCommand
from django.utils import timezone

from quiniela.models import Match

# (mes, día) -> lista de "Local vs Visitante"
CALENDARIO_2026 = {
    (6, 11): [
        "México vs Sudáfrica",
        "Corea del Sur vs República Checa",
    ],
    (6, 12): [
        "Canadá vs Bosnia y Herzegovina",
        "Estados Unidos vs Paraguay",
    ],
    (6, 13): [
        "Catar vs Suiza",
        "Brasil vs Marruecos",
        "Haití vs Escocia",
        "Australia vs Turquía",
    ],
    (6, 14): [
        "Alemania vs Curazao",
        "Países Bajos vs Japón",
        "Costa de Marfil vs Ecuador",
        "Suecia vs Túnez",
    ],
    (6, 15): [
        "España vs Cabo Verde",
        "Bélgica vs Egipto",
        "Arabia Saudí vs Uruguay",
        "Irán vs Nueva Zelanda",
    ],
    (6, 16): [
        "Francia vs Senegal",
        "Irak vs Noruega",
        "Argentina vs Argelia",
        "Austria vs Jordania",
    ],
    (6, 17): [
        "Portugal vs RD Congo",
        "Uzbekistán vs Colombia",
        "Inglaterra vs Croacia",
        "Ghana vs Panamá",
    ],
    (6, 18): [
        "República Checa vs Sudáfrica",
        "México vs Corea del Sur",
        "Suiza vs Bosnia",
        "Canadá vs Catar",
    ],
    (6, 19): [
        "Marruecos vs Haití",
        "Brasil vs Escocia",
        "Paraguay vs Australia",
        "Estados Unidos vs Turquía",
    ],
    (6, 20): [
        "Curazao vs Costa de Marfil",
        "Alemania vs Ecuador",
        "Países Bajos vs Suecia",
        "Túnez vs Japón",
    ],
    (6, 21): [
        "Bélgica vs Irán",
        "Nueva Zelanda vs Egipto",
        "España vs Arabia Saudí",
        "Uruguay vs Cabo Verde",
    ],
    (6, 22): [
        "Francia vs Irak",
        "Noruega vs Senegal",
        "Argentina vs Austria",
        "Jordania vs Argelia",
    ],
    (6, 23): [
        "Portugal vs Uzbekistán",
        "Colombia vs RD Congo",
        "Inglaterra vs Ghana",
        "Panamá vs Croacia",
    ],
    (6, 24): [
        "República Checa vs México",
        "Sudáfrica vs Corea del Sur",
        "Suiza vs Canadá",
        "Bosnia vs Catar",
    ],
    (6, 25): [
        "Marruecos vs Escocia",
        "Brasil vs Haití",
        "Turquía vs Paraguay",
        "Estados Unidos vs Australia",
        "Japón vs Suecia",
        "Túnez vs Países Bajos",
    ],
    (6, 26): [
        "Egipto vs Irán",
        "Nueva Zelanda vs Bélgica",
        "Cabo Verde vs Arabia Saudí",
        "Uruguay vs España",
        "Noruega vs Francia",
        "Senegal vs Irak",
    ],
    (6, 27): [
        "Argelia vs Austria",
        "Jordania vs Argentina",
        "Colombia vs Portugal",
        "RD Congo vs Uzbekistán",
        "Panamá vs Inglaterra",
        "Croacia vs Ghana",
    ],
}

HORARIOS_DIA = [time(13, 0), time(16, 0), time(19, 0), time(21, 30)]


def parsear_partido(linea: str) -> tuple[str, str]:
    local, visitante = [p.strip() for p in linea.split(" vs ", 1)]
    return local, visitante


class Command(BaseCommand):
    help = "Carga partidos del calendario y asigna Partido Estrella al primero de cada día."

    def add_arguments(self, parser):
        parser.add_argument(
            "--clear",
            action="store_true",
            help="Elimina todos los partidos antes de cargar.",
        )

    def handle(self, *args, **options):
        if options["clear"]:
            deleted, _ = Match.objects.all().delete()
            self.stdout.write(self.style.WARNING(f"Eliminados {deleted} registros."))

        creados = 0
        for (mes, dia), partidos in sorted(CALENDARIO_2026.items()):
            for idx, linea in enumerate(partidos):
                local, visitante = parsear_partido(linea)
                hora = HORARIOS_DIA[idx % len(HORARIOS_DIA)]
                naive = datetime(2026, mes, dia, hora.hour, hora.minute)
                fecha_hora = timezone.make_aware(naive)
                es_estrella = idx == 0

                match, created = Match.objects.get_or_create(
                    equipo_local=local,
                    equipo_visitante=visitante,
                    fecha_hora=fecha_hora,
                    defaults={"es_resultado_exacto": es_estrella},
                )
                if not created and match.es_resultado_exacto != es_estrella:
                    match.es_resultado_exacto = es_estrella
                    match.save(update_fields=["es_resultado_exacto"])

                if created:
                    creados += 1
                    estrella = " [ESTRELLA]" if es_estrella else ""
                    self.stdout.write(
                        f"  + {fecha_hora.date()} {local} vs {visitante}{estrella}"
                    )

        estrellas = Match.objects.filter(es_resultado_exacto=True).count()
        total = Match.objects.count()
        self.stdout.write(
            self.style.SUCCESS(
                f"\nListo: {creados} partidos nuevos. Total: {total}. "
                f"Partidos estrella: {estrellas}."
            )
        )
