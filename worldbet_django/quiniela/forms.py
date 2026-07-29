from django import forms
from django.core.exceptions import ValidationError

from quiniela.models import KnockoutMatch, Match, Prediction, Signo


def construir_formulario_dia(partidos, predicciones_por_partido, requeridos=True):
    fields = {}
    for partido in partidos:
        pred = predicciones_por_partido.get(partido.id)
        if partido.es_resultado_exacto:
            fields[f"goles_local_{partido.id}"] = forms.IntegerField(
                min_value=0,
                max_value=20,
                required=requeridos,
                initial=pred.goles_local_prediccion if pred else None,
            )
            fields[f"goles_visitante_{partido.id}"] = forms.IntegerField(
                min_value=0,
                max_value=20,
                required=requeridos,
                initial=pred.goles_visitante_prediccion if pred else None,
            )
        else:
            fields[f"signo_{partido.id}"] = forms.ChoiceField(
                choices=[("", "—")] + list(Signo.choices),
                required=requeridos,
                initial=pred.prediccion_1X2 if pred else "",
            )

    return type("PrediccionesDiaForm", (forms.Form,), fields)


def validar_pronosticos_dia_completos(partidos, data) -> list[str]:
    """Devuelve lista de nombres de partidos sin pronóstico."""
    faltantes = []
    for partido in partidos:
        if partido.es_resultado_exacto:
            gl = data.get(f"goles_local_{partido.id}")
            gv = data.get(f"goles_visitante_{partido.id}")
            if gl is None or gl == "" or gv is None or gv == "":
                faltantes.append(str(partido))
        else:
            signo = data.get(f"signo_{partido.id}")
            if not signo:
                faltantes.append(str(partido))
    return faltantes


def guardar_predicciones_dia(usuario, partidos, cleaned_data):
    for partido in partidos:
        if partido.es_resultado_exacto:
            defaults = {
                "goles_local_prediccion": cleaned_data[f"goles_local_{partido.id}"],
                "goles_visitante_prediccion": cleaned_data[
                    f"goles_visitante_{partido.id}"
                ],
                "prediccion_1X2": None,
            }
        else:
            defaults = {
                "prediccion_1X2": cleaned_data[f"signo_{partido.id}"],
                "goles_local_prediccion": None,
                "goles_visitante_prediccion": None,
            }

        pred, _ = Prediction.objects.get_or_create(
            usuario=usuario,
            partido=partido,
            defaults=defaults,
        )
        for key, value in defaults.items():
            setattr(pred, key, value)
        pred.save()


class PrediccionesDiaCompletaForm(forms.Form):
    """Validación explícita tras el formulario dinámico."""

    @staticmethod
    def asegurar_dia_completo(partidos, cleaned_data):
        faltantes = validar_pronosticos_dia_completos(partidos, cleaned_data)
        if faltantes:
            raise ValidationError(
                "Debes pronosticar TODOS los partidos del día antes de guardar. "
                f"Faltan: {', '.join(faltantes[:5])}"
                + ("..." if len(faltantes) > 5 else "")
            )


class MatchResultForm(forms.ModelForm):
    """Formulario para ingresar resultados de partidos (1x2 y exacto)."""

    class Meta:
        model = Match
        fields = ["goles_local_real", "goles_visitante_real"]
        widgets = {
            "goles_local_real": forms.NumberInput(attrs={
                "class": "form-input",
                "min": "0",
                "max": "20",
                "placeholder": "Goles local"
            }),
            "goles_visitante_real": forms.NumberInput(attrs={
                "class": "form-input",
                "min": "0",
                "max": "20",
                "placeholder": "Goles visitante"
            }),
        }


class KnockoutMatchResultForm(forms.ModelForm):
    """Formulario para ingresar resultados de partidos eliminatorios."""

    class Meta:
        model = KnockoutMatch
        fields = ["goles_local_real", "goles_visitante_real"]
        widgets = {
            "goles_local_real": forms.NumberInput(attrs={
                "class": "form-input",
                "min": "0",
                "max": "20",
                "placeholder": "Goles local"
            }),
            "goles_visitante_real": forms.NumberInput(attrs={
                "class": "form-input",
                "min": "0",
                "max": "20",
                "placeholder": "Goles visitante"
            }),
        }
