from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models


class Signo(models.TextChoices):
    LOCAL = "1", "1 (Local)"
    EMPATE = "X", "X (Empate)"
    VISITANTE = "2", "2 (Visitante)"


def calcular_signo(goles_local: int, goles_visitante: int) -> str:
    if goles_local > goles_visitante:
        return Signo.LOCAL
    if goles_local < goles_visitante:
        return Signo.VISITANTE
    return Signo.EMPATE


class Match(models.Model):
    equipo_local = models.CharField(max_length=120)
    equipo_visitante = models.CharField(max_length=120)
    fecha_hora = models.DateTimeField(db_index=True)
    goles_local_real = models.PositiveSmallIntegerField(null=True, blank=True)
    goles_visitante_real = models.PositiveSmallIntegerField(null=True, blank=True)
    signo_real = models.CharField(
        max_length=1,
        choices=Signo.choices,
        null=True,
        blank=True,
        editable=False,
    )
    es_resultado_exacto = models.BooleanField(
        default=False,
        verbose_name="Partido estrella (resultado exacto)",
    )

    class Meta:
        ordering = ["fecha_hora", "id"]
        verbose_name = "Partido"
        verbose_name_plural = "Partidos"

    def __str__(self):
        return f"{self.equipo_local} vs {self.equipo_visitante}"

    @property
    def fecha_dia(self):
        return self.fecha_hora.date()

    @property
    def resultado_cargado(self) -> bool:
        return (
            self.goles_local_real is not None
            and self.goles_visitante_real is not None
        )

    def actualizar_signo_real(self):
        if self.resultado_cargado:
            self.signo_real = calcular_signo(
                self.goles_local_real,
                self.goles_visitante_real,
            )
        else:
            self.signo_real = None

    def save(self, *args, **kwargs):
        self.actualizar_signo_real()
        super().save(*args, **kwargs)


class Prediction(models.Model):
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="predicciones",
    )
    partido = models.ForeignKey(
        Match,
        on_delete=models.CASCADE,
        related_name="predicciones",
    )
    prediccion_1X2 = models.CharField(
        max_length=1,
        choices=Signo.choices,
        null=True,
        blank=True,
    )
    goles_local_prediccion = models.PositiveSmallIntegerField(null=True, blank=True)
    goles_visitante_prediccion = models.PositiveSmallIntegerField(
        null=True, blank=True
    )

    class Meta:
        unique_together = ("usuario", "partido")
        verbose_name = "Predicción"
        verbose_name_plural = "Predicciones"

    def __str__(self):
        return f"{self.usuario} → {self.partido}"

    def clean(self):
        partido = self.partido
        if partido.es_resultado_exacto:
            if (
                self.goles_local_prediccion is None
                or self.goles_visitante_prediccion is None
            ):
                raise ValidationError(
                    "El partido estrella requiere marcador exacto (goles local y visitante)."
                )
            if self.prediccion_1X2:
                raise ValidationError(
                    "En partidos estrella no uses predicción 1X2; indica el marcador."
                )
        else:
            if not self.prediccion_1X2:
                raise ValidationError(
                    "Los partidos normales requieren pronóstico 1, X o 2."
                )
            if (
                self.goles_local_prediccion is not None
                or self.goles_visitante_prediccion is not None
            ):
                raise ValidationError(
                    "Los partidos normales solo admiten pronóstico 1X2."
                )

    @property
    def signo_predicho(self) -> str | None:
        if self.partido.es_resultado_exacto:
            if (
                self.goles_local_prediccion is None
                or self.goles_visitante_prediccion is None
            ):
                return None
            return calcular_signo(
                self.goles_local_prediccion,
                self.goles_visitante_prediccion,
            )
        return self.prediccion_1X2

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)


class KnockoutRound(models.TextChoices):
    R32 = "R32", "Dieciseisavos"
    R16 = "R16", "Octavos"
    QF = "QF", "Cuartos"
    SF = "SF", "Semifinal"
    F = "F", "Final"


class KnockoutMatch(models.Model):
    """Partido de eliminatorias (resultados en admin)."""

    match_id = models.CharField(max_length=16, unique=True, verbose_name="ID partido")
    round = models.CharField(max_length=8, choices=KnockoutRound.choices, db_index=True)
    equipo_local = models.CharField(max_length=120, blank=True)
    equipo_visitante = models.CharField(max_length=120, blank=True)
    goles_local_real = models.PositiveSmallIntegerField(null=True, blank=True)
    goles_visitante_real = models.PositiveSmallIntegerField(null=True, blank=True)
    ganador = models.CharField(max_length=120, blank=True, editable=False)

    class Meta:
        ordering = ["match_id"]
        verbose_name = "Partido eliminatoria"
        verbose_name_plural = "Partidos eliminatoria"

    def __str__(self):
        return self.match_id

    @property
    def resultado_cargado(self) -> bool:
        return (
            self.goles_local_real is not None
            and self.goles_visitante_real is not None
        )

    def save(self, *args, **kwargs):
        if self.resultado_cargado:
            if self.goles_local_real > self.goles_visitante_real:
                self.ganador = self.equipo_local
            elif self.goles_visitante_real > self.goles_local_real:
                self.ganador = self.equipo_visitante
            else:
                self.ganador = ""
        else:
            self.ganador = ""
        super().save(*args, **kwargs)


class RouletteResult(models.Model):
    """Resultado de la ruleta voluntaria del Roulette Day."""
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="roulette_results",
    )
    fecha_ruleta = models.DateField(help_text="Fecha del Roulette Day", null=True, blank=True)
    puntos = models.IntegerField(
        choices=[(-2, "-2"), (-1, "-1"), (0, "0"), (1, "1"), (2, "2")]
    )
    fecha_giro = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Resultado de ruleta"
        verbose_name_plural = "Resultados de ruleta"
        ordering = ["-fecha_giro"]
        unique_together = ("usuario", "fecha_ruleta")

    def __str__(self):
        return f"{self.usuario} → {self.puntos} pts ({self.fecha_ruleta})"


class ExtraPointsPrediction(models.Model):
    """Predicciones de puntos extra (mejor jugador, mejor jugador joven, semifinalistas, finalistas, ganador)."""
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="extra_predictions",
    )
    mejor_jugador = models.CharField(
        max_length=100,
        help_text="Nombre del mejor jugador del mundial",
        null=True,
        blank=True,
    )
    mejor_jugador_joven = models.CharField(
        max_length=100,
        help_text="Nombre del mejor jugador joven del mundial",
        null=True,
        blank=True,
    )
    semifinalistas = models.JSONField(
        default=list,
        help_text="Lista de equipos semifinalistas (máximo 4)",
        blank=True,
    )
    finalistas = models.JSONField(
        default=list,
        help_text="Lista de equipos finalistas (máximo 2)",
        blank=True,
    )
    ganador_mundial = models.CharField(
        max_length=100,
        help_text="Equipo ganador del mundial",
        null=True,
        blank=True,
    )
    completado = models.BooleanField(
        default=False,
        help_text="Indica si el usuario ha completado todas sus predicciones",
    )
    fecha_prediccion = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Predicción de puntos extra"
        verbose_name_plural = "Predicciones de puntos extra"
        unique_together = ("usuario",)

    def __str__(self):
        return f"{self.usuario} - Mejor: {self.mejor_jugador}, Joven: {self.mejor_jugador_joven}"


class ExtraPointsWinners(models.Model):
    """Ganadores de puntos extra definidos por el administrador."""
    mejor_jugador = models.CharField(
        max_length=100,
        help_text="Nombre del mejor jugador del mundial",
        null=True,
        blank=True,
    )
    mejor_jugador_joven = models.CharField(
        max_length=100,
        help_text="Nombre del mejor jugador joven del mundial",
        null=True,
        blank=True,
    )
    semifinalistas = models.JSONField(
        default=list,
        help_text="Lista de equipos semifinalistas (máximo 4)",
        blank=True,
    )
    finalistas = models.JSONField(
        default=list,
        help_text="Lista de equipos finalistas (máximo 2)",
        blank=True,
    )
    ganador_mundial = models.CharField(
        max_length=100,
        help_text="Equipo ganador del mundial",
        null=True,
        blank=True,
    )
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Ganador de puntos extra"
        verbose_name_plural = "Ganadores de puntos extra"

    def __str__(self):
        return f"Ganadores - Mejor: {self.mejor_jugador}, Ganador: {self.ganador_mundial}"
