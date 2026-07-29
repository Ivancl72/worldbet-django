import random
from datetime import date, timedelta

from django.contrib.auth import get_user_model
from django.core.management import BaseCommand, CommandError

from quiniela.models import Match, Prediction, RouletteResult, Signo

User = get_user_model()

TEST_USER_PREFIX = "testuser_"
DEFAULT_PASSWORD = "Test1234!"


def _random_wrong_sign(actual_sign: str) -> str:
    signs = [choice.value for choice in Signo]
    wrong_choices = [sign for sign in signs if sign != actual_sign]
    return random.choice(wrong_choices)


def _score_for_sign(sign: str, local: int, visitante: int) -> tuple[int, int]:
    if sign == Signo.LOCAL:
        return max(local, visitante + 1), visitante
    if sign == Signo.VISITANTE:
        return local, max(visitante, local + 1)
    return max(local, visitante), max(local, visitante)


class Command(BaseCommand):
    help = "Crea usuarios de prueba con predicciones y resultados de ruleta, o limpia los datos de prueba."

    def add_arguments(self, parser):
        parser.add_argument(
            "--count",
            type=int,
            default=50,
            help="Número de usuarios de prueba a crear.",
        )
        parser.add_argument(
            "--clear",
            action="store_true",
            help="Eliminar los usuarios de prueba creados previamente.",
        )
        parser.add_argument(
            "--password",
            default=DEFAULT_PASSWORD,
            help="Contraseña base para los usuarios de prueba.",
        )

    def handle(self, *args, **options):
        if options["clear"]:
            self._clear_test_users()
            return

        count = options["count"]
        password = options["password"]
        self._create_test_users(count, password)

    def _clear_test_users(self):
        users = User.objects.filter(username__startswith=TEST_USER_PREFIX)
        total = users.count()
        if total == 0:
            self.stdout.write(self.style.WARNING("No se encontraron usuarios de prueba para eliminar."))
            return

        users.delete()
        self.stdout.write(self.style.SUCCESS(f"Eliminados {total} usuarios de prueba y sus datos relacionados."))

    def _create_test_users(self, count: int, password: str):
        matches = list(Match.objects.order_by("fecha_hora"))
        if not matches:
            raise CommandError("No hay partidos cargados en la base de datos. Usa seed_matches antes de crear usuarios de prueba.")

        played_matches = [m for m in matches if m.resultado_cargado]
        if not played_matches:
            self.stdout.write(self.style.WARNING(
                "No hay partidos con resultado cargado. Se crearán predicciones, pero no sumarán puntos hasta que existan resultados."
            ))

        created = 0
        for index in range(1, count + 1):
            username = f"{TEST_USER_PREFIX}{index}"
            user, created_user = User.objects.get_or_create(
                username=username,
                defaults={"email": f"{username}@example.com", "is_active": True},
            )
            if created_user:
                user.set_password(password)
                user.save()
                created += 1

            self._create_predictions_for_user(user, matches, played_matches)
            self._create_roulette_results_for_user(user)

            self.stdout.write(self.style.SUCCESS(f"Usuario listo: {username}"))

        self.stdout.write(self.style.SUCCESS(
            f"Hecho: {count} usuarios de prueba preparados. Contraseña base: '{password}'."
        ))
        self.stdout.write(
            "Borra todos los datos de prueba con 'python manage.py seed_test_users --clear'."
        )

    def _create_predictions_for_user(self, user, matches, played_matches):
        seeds = random.sample(matches, min(len(matches), 10))
        for partido in seeds:
            kwargs = {"usuario": user, "partido": partido}
            if partido.es_resultado_exacto:
                if partido.resultado_cargado and random.random() < 0.7:
                    goles_local = partido.goles_local_real
                    goles_visitante = partido.goles_visitante_real
                else:
                    if partido.resultado_cargado:
                        correct_sign = partido.signo_real or random.choice([s.value for s in Signo])
                    else:
                        correct_sign = random.choice([s.value for s in Signo])
                    if random.random() < 0.6:
                        goles_local, goles_visitante = _score_for_sign(correct_sign, 1, 0)
                    else:
                        wrong_sign = _random_wrong_sign(correct_sign)
                        goles_local, goles_visitante = _score_for_sign(wrong_sign, 0, 1)
                kwargs.update(
                    {
                        "goles_local_prediccion": goles_local,
                        "goles_visitante_prediccion": goles_visitante,
                    }
                )
            else:
                if partido.resultado_cargado and random.random() < 0.75:
                    signo = partido.signo_real or random.choice([s.value for s in Signo])
                else:
                    signo = random.choice([s.value for s in Signo])
                kwargs["prediccion_1X2"] = signo

            Prediction.objects.update_or_create(
                usuario=user,
                partido=partido,
                defaults={
                    "prediccion_1X2": kwargs.get("prediccion_1X2"),
                    "goles_local_prediccion": kwargs.get("goles_local_prediccion"),
                    "goles_visitante_prediccion": kwargs.get("goles_visitante_prediccion"),
                },
            )

    def _create_roulette_results_for_user(self, user):
        dates = [date.today() - timedelta(days=i) for i in range(2)]
        for fecha in dates:
            RouletteResult.objects.update_or_create(
                usuario=user,
                fecha_ruleta=fecha,
                defaults={"puntos": random.choice([1, 2])},
            )
