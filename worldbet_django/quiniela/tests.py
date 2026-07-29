from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from quiniela.forms import validar_pronosticos_dia_completos
from quiniela.services.bracket import construir_cuadro_completo, construir_dieciseisavos
from quiniela.services.group_standings import calcular_clasificacion_grupos
from quiniela.models import KnockoutMatch, KnockoutRound, Match, Prediction, Signo, calcular_signo
from quiniela.services.schedule import (
    agrupar_partidos_por_dia,
    estado_del_dia,
    obtener_dia_apuesta_activo,
    puede_apostar_en_dia,
)
from quiniela.services.scoring import puntos_prediccion, puntos_totales_usuario
from quiniela.team_flags import flag_code_for_team


class SignoTests(TestCase):
    def test_calcular_signo(self):
        self.assertEqual(calcular_signo(2, 1), Signo.LOCAL)
        self.assertEqual(calcular_signo(1, 1), Signo.EMPATE)
        self.assertEqual(calcular_signo(0, 3), Signo.VISITANTE)


class MatchTests(TestCase):
    def test_signo_real_al_guardar(self):
        partido = Match.objects.create(
            equipo_local="A",
            equipo_visitante="B",
            fecha_hora="2026-06-11 13:00:00+02:00",
            goles_local_real=2,
            goles_visitante_real=1,
        )
        self.assertEqual(partido.signo_real, Signo.LOCAL)


class ScoringTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("tester", password="pass")
        self.partido_normal = Match.objects.create(
            equipo_local="A",
            equipo_visitante="B",
            fecha_hora="2026-06-11 16:00:00+02:00",
            goles_local_real=1,
            goles_visitante_real=0,
            es_resultado_exacto=False,
        )
        self.partido_estrella = Match.objects.create(
            equipo_local="C",
            equipo_visitante="D",
            fecha_hora="2026-06-11 13:00:00+02:00",
            goles_local_real=2,
            goles_visitante_real=1,
            es_resultado_exacto=True,
        )

    def test_puntos_1x2_acierto(self):
        pred = Prediction.objects.create(
            usuario=self.user,
            partido=self.partido_normal,
            prediccion_1X2=Signo.LOCAL,
        )
        self.assertEqual(puntos_prediccion(pred, self.partido_normal), 1)

    def test_puntos_1x2_fallo(self):
        pred = Prediction.objects.create(
            usuario=self.user,
            partido=self.partido_normal,
            prediccion_1X2=Signo.EMPATE,
        )
        self.assertEqual(puntos_prediccion(pred, self.partido_normal), 0)

    def test_puntos_estrella_exacto(self):
        pred = Prediction.objects.create(
            usuario=self.user,
            partido=self.partido_estrella,
            goles_local_prediccion=2,
            goles_visitante_prediccion=1,
        )
        self.assertEqual(puntos_prediccion(pred, self.partido_estrella), 3)

    def test_puntos_estrella_solo_signo(self):
        pred = Prediction.objects.create(
            usuario=self.user,
            partido=self.partido_estrella,
            goles_local_prediccion=3,
            goles_visitante_prediccion=2,
        )
        self.assertEqual(puntos_prediccion(pred, self.partido_estrella), 1)

    def test_puntos_estrella_fallo_total(self):
        pred = Prediction.objects.create(
            usuario=self.user,
            partido=self.partido_estrella,
            goles_local_prediccion=0,
            goles_visitante_prediccion=2,
        )
        self.assertEqual(puntos_prediccion(pred, self.partido_estrella), 0)

    def test_total_usuario(self):
        Prediction.objects.create(
            usuario=self.user,
            partido=self.partido_normal,
            prediccion_1X2=Signo.LOCAL,
        )
        Prediction.objects.create(
            usuario=self.user,
            partido=self.partido_estrella,
            goles_local_prediccion=2,
            goles_visitante_prediccion=1,
        )
        self.assertEqual(puntos_totales_usuario(self.user), 4)


class ScheduleTests(TestCase):
    def test_dia_activo_es_el_primero_sin_resultados(self):
        m1 = Match.objects.create(
            equipo_local="México",
            equipo_visitante="Sudáfrica",
            fecha_hora="2026-06-11 13:00:00+02:00",
        )
        Match.objects.create(
            equipo_local="Corea del Sur",
            equipo_visitante="República Checa",
            fecha_hora="2026-06-11 16:00:00+02:00",
        )
        Match.objects.create(
            equipo_local="Canadá",
            equipo_visitante="Bosnia",
            fecha_hora="2026-06-12 13:00:00+02:00",
        )
        grupos = agrupar_partidos_por_dia(Match.objects.all())
        activo = obtener_dia_apuesta_activo(grupos)
        self.assertEqual(activo, m1.fecha_hora.date())

    def test_desbloquea_siguiente_dia_con_resultados_completos(self):
        Match.objects.create(
            equipo_local="A",
            equipo_visitante="B",
            fecha_hora="2026-06-11 13:00:00+02:00",
            goles_local_real=1,
            goles_visitante_real=0,
        )
        m2 = Match.objects.create(
            equipo_local="C",
            equipo_visitante="D",
            fecha_hora="2026-06-12 13:00:00+02:00",
        )
        grupos = agrupar_partidos_por_dia(Match.objects.all())
        activo = obtener_dia_apuesta_activo(grupos)
        self.assertEqual(activo, m2.fecha_hora.date())

    def test_estados_dia(self):
        d1 = __import__("datetime").date(2026, 6, 11)
        d2 = __import__("datetime").date(2026, 6, 12)
        self.assertEqual(estado_del_dia(d1, d1), "activo")
        self.assertEqual(estado_del_dia(d2, d1), "bloqueado")
        self.assertFalse(puede_apostar_en_dia(d2, d1))


class FlagTests(TestCase):
    def test_banderas_conocidas(self):
        self.assertEqual(flag_code_for_team("México"), "mx")
        self.assertEqual(flag_code_for_team("España"), "es")


class GroupStandingsTests(TestCase):
    def test_puntos_victoria_y_empate(self):
        Match.objects.create(
            equipo_local="México",
            equipo_visitante="Sudáfrica",
            fecha_hora="2026-06-11 13:00:00+02:00",
            goles_local_real=2,
            goles_visitante_real=1,
        )
        Match.objects.create(
            equipo_local="Corea del Sur",
            equipo_visitante="República Checa",
            fecha_hora="2026-06-11 16:00:00+02:00",
            goles_local_real=1,
            goles_visitante_real=1,
        )
        grupos = calcular_clasificacion_grupos()
        grupo_a = next(g for g in grupos if g["id"] == "A")
        mexico = next(e for e in grupo_a["equipos"] if e["nombre"] == "México")
        sudafrica = next(e for e in grupo_a["equipos"] if e["nombre"] == "Sudáfrica")
        corea = next(e for e in grupo_a["equipos"] if e["nombre"] == "Corea del Sur")
        self.assertEqual(mexico["pts"], 3)
        self.assertEqual(sudafrica["pts"], 0)
        self.assertEqual(corea["pts"], 1)
        self.assertEqual(mexico["posicion"], 1)

    def test_alias_bosnia(self):
        Match.objects.create(
            equipo_local="Suiza",
            equipo_visitante="Bosnia",
            fecha_hora="2026-06-18 13:00:00+02:00",
            goles_local_real=0,
            goles_visitante_real=1,
        )
        grupos = calcular_clasificacion_grupos()
        grupo_b = next(g for g in grupos if g["id"] == "B")
        bosnia = next(e for e in grupo_b["equipos"] if e["nombre"] == "Bosnia y Herzegovina")
        self.assertEqual(bosnia["pts"], 3)


class BracketTests(TestCase):
    def test_r32_partido_1_mapping(self):
        grupos = calcular_clasificacion_grupos()
        r32 = construir_dieciseisavos(grupos)
        p1 = r32[0]
        self.assertEqual(p1.local.placeholder, "1.ºA")
        self.assertEqual(p1.visitante.placeholder, "2.ºB")

    def test_mejores_terceros_en_partidos_13_16(self):
        grupos = calcular_clasificacion_grupos()
        r32 = construir_dieciseisavos(grupos)
        p13 = r32[12]
        self.assertIn("3", p13.local.placeholder + p13.visitante.placeholder)

    def test_cuadro_layout_simetrico(self):
        cuadro = construir_cuadro_completo()
        self.assertEqual(len(cuadro["left"]["r32"]), 8)
        self.assertEqual(len(cuadro["right"]["r32"]), 8)
        self.assertEqual(len(cuadro["left"]["r16"]), 4)
        self.assertEqual(len(cuadro["right"]["r16"]), 4)
        self.assertIsNotNone(cuadro["final"])
        self.assertEqual(cuadro["final"]["label"], "Final")
        self.assertEqual(cuadro["left"]["r32"][0]["label"], "P1")
        self.assertEqual(cuadro["right"]["r32"][0]["label"], "P9")


class ResultadosViewTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("viewer", password="pass")
        self.client.login(username="viewer", password="pass")

    def test_solo_muestra_partidos_con_resultado_completo(self):
        publicado = Match.objects.create(
            equipo_local="México",
            equipo_visitante="Sudáfrica",
            fecha_hora="2026-06-11 16:00:00+02:00",
            goles_local_real=2,
            goles_visitante_real=1,
        )
        Match.objects.create(
            equipo_local="Corea del Sur",
            equipo_visitante="Dinamarca",
            fecha_hora="2026-06-11 19:00:00+02:00",
        )
        KnockoutMatch.objects.create(
            match_id="P1",
            round=KnockoutRound.R32,
            equipo_local="México",
            equipo_visitante="Brasil",
            goles_local_real=1,
            goles_visitante_real=0,
        )
        KnockoutMatch.objects.create(
            match_id="P2",
            round=KnockoutRound.R32,
            equipo_local="Argentina",
            equipo_visitante="Francia",
        )

        response = self.client.get(reverse("quiniela:resultados"))
        self.assertEqual(response.status_code, 200)
        content = response.content.decode()
        self.assertIn("México", content)
        self.assertIn("Sudáfrica", content)
        self.assertNotIn("Corea del Sur", content)
        self.assertIn("Brasil", content)
        self.assertNotIn("Francia", content)
        self.assertIn(publicado.equipo_local, content)

    def test_requiere_login(self):
        self.client.logout()
        response = self.client.get(reverse("quiniela:resultados"))
        self.assertEqual(response.status_code, 302)


class RankingProfileViewTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("viewer", password="pass")
        self.client.login(username="viewer", password="pass")

    def test_ranking_profile_requiere_login(self):
        self.client.logout()
        response = self.client.get(reverse("quiniela:ranking_profile", args=[self.user.id]))
        self.assertEqual(response.status_code, 302)

    def test_ranking_profile_muestra_desglose(self):
        partido = Match.objects.create(
            equipo_local="República Checa",
            equipo_visitante="Corea del Sur",
            fecha_hora="2026-06-11 16:00:00+02:00",
            goles_local_real=1,
            goles_visitante_real=0,
            es_resultado_exacto=False,
        )
        Prediction.objects.create(
            usuario=self.user,
            partido=partido,
            prediccion_1X2=Signo.LOCAL,
        )

        response = self.client.get(reverse("quiniela:ranking_profile", args=[self.user.id]))
        self.assertEqual(response.status_code, 200)
        content = response.content.decode()
        self.assertIn("República Checa vs Corea del Sur", content)
        self.assertIn("+1", content)
        self.assertIn("viewer", content)


class ValidacionDiaTests(TestCase):
    def test_detecta_faltantes(self):
        p = Match.objects.create(
            equipo_local="A",
            equipo_visitante="B",
            fecha_hora="2026-06-11 13:00:00+02:00",
        )
        faltan = validar_pronosticos_dia_completos([p], {f"signo_{p.id}": ""})
        self.assertEqual(len(faltan), 1)
