from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin
from django.contrib.auth.models import User

from quiniela.models import KnockoutMatch, Match, Prediction


@admin.register(Match)
class MatchAdmin(admin.ModelAdmin):
    list_display = (
        "equipo_local",
        "equipo_visitante",
        "fecha_hora",
        "es_resultado_exacto",
        "goles_local_real",
        "goles_visitante_real",
        "signo_real",
    )
    list_filter = ("es_resultado_exacto", "fecha_hora")
    search_fields = ("equipo_local", "equipo_visitante")
    readonly_fields = ("signo_real",)
    ordering = ("fecha_hora",)

    fieldsets = (
        (
            None,
            {
                "fields": (
                    "equipo_local",
                    "equipo_visitante",
                    "fecha_hora",
                    "es_resultado_exacto",
                )
            },
        ),
        (
            "Resultado real",
            {
                "fields": (
                    "goles_local_real",
                    "goles_visitante_real",
                    "signo_real",
                ),
                "description": "Al guardar los goles, el signo (1/X/2) se calcula automáticamente.",
            },
        ),
    )


@admin.register(KnockoutMatch)
class KnockoutMatchAdmin(admin.ModelAdmin):
    list_display = (
        "match_id",
        "round",
        "equipo_local",
        "equipo_visitante",
        "goles_local_real",
        "goles_visitante_real",
        "ganador",
    )
    list_filter = ("round",)
    search_fields = ("match_id", "equipo_local", "equipo_visitante")
    readonly_fields = ("ganador",)
    ordering = ("match_id",)


@admin.register(Prediction)
class PredictionAdmin(admin.ModelAdmin):
    list_display = (
        "usuario",
        "partido",
        "prediccion_1X2",
        "goles_local_prediccion",
        "goles_visitante_prediccion",
    )
    list_filter = ("partido__fecha_hora",)
    search_fields = ("usuario__username", "partido__equipo_local")


class QuinielaUserAdmin(DjangoUserAdmin):
    """Solo el administrador crea cuentas y asigna contraseñas."""

    list_display = ("username", "email", "first_name", "last_name", "is_staff", "last_login")
    search_fields = ("username", "email", "first_name", "last_name")

    def get_fieldsets(self, request, obj=None):
        fieldsets = super().get_fieldsets(request, obj)
        if obj is None:
            return fieldsets
        return fieldsets


admin.site.unregister(User)
admin.site.register(User, QuinielaUserAdmin)
