from django.contrib.auth import get_user_model
from django.db.models import Sum

from quiniela.models import Match, Prediction, RouletteResult, ExtraPointsPrediction, ExtraPointsWinners, calcular_signo
from quiniela.services.extra_players import PUNTOS_EXTRA_ACIERTO

User = get_user_model()


def puntos_prediccion(prediccion: Prediction, partido: Match) -> int:
    if not partido.resultado_cargado:
        return 0

    signo_real = partido.signo_real

    if partido.es_resultado_exacto:
        if (
            prediccion.goles_local_prediccion is None
            or prediccion.goles_visitante_prediccion is None
        ):
            return 0
        if (
            prediccion.goles_local_prediccion == partido.goles_local_real
            and prediccion.goles_visitante_prediccion == partido.goles_visitante_real
        ):
            return 3
        signo_pred = calcular_signo(
            prediccion.goles_local_prediccion,
            prediccion.goles_visitante_prediccion,
        )
        if signo_pred == signo_real:
            return 1
        return 0

    if prediccion.prediccion_1X2 and prediccion.prediccion_1X2 == signo_real:
        return 1
    return 0


def detalle_puntos_usuario(usuario) -> dict:
    predicciones = (
        Prediction.objects.filter(
            usuario=usuario,
            partido__goles_local_real__isnull=False,
            partido__goles_visitante_real__isnull=False,
        )
        .select_related("partido")
        .order_by("-partido__fecha_hora")
    )

    detalle_partidos = []
    puntos_partidos = 0
    for prediccion in predicciones:
        partido = prediccion.partido
        puntos = puntos_prediccion(prediccion, partido)
        puntos_partidos += puntos
        if puntos <= 0:
            continue
        if partido.es_resultado_exacto:
            pred_text = (
                f"{prediccion.goles_local_prediccion}-{prediccion.goles_visitante_prediccion}"
                if prediccion.goles_local_prediccion is not None
                and prediccion.goles_visitante_prediccion is not None
                else "No predicho"
            )
        else:
            pred_text = prediccion.prediccion_1X2 or "No predicho"

        detalle_partidos.append(
            {
                "match": f"{partido.equipo_local} vs {partido.equipo_visitante}",
                "fecha": partido.fecha_hora,
                "resultado": f"{partido.goles_local_real}-{partido.goles_visitante_real}",
                "prediccion": pred_text,
                "puntos": puntos,
                "es_estrella": partido.es_resultado_exacto,
            }
        )

    roulette_items = []
    puntos_ruleta = 0
    for resultado in RouletteResult.objects.filter(usuario=usuario).order_by("fecha_ruleta"):
        roulette_items.append(
            {
                "fecha": resultado.fecha_ruleta,
                "puntos": resultado.puntos,
            }
        )
        puntos_ruleta += resultado.puntos

    extra_items = []
    puntos_extra = 0
    extra_prediction = ExtraPointsPrediction.objects.filter(usuario=usuario).first()
    ganadores_extra = ExtraPointsWinners.objects.first()
    if extra_prediction:
        if ganadores_extra:
            mejor_jugador_puntos = (
                PUNTOS_EXTRA_ACIERTO
                if ganadores_extra.mejor_jugador
                and extra_prediction.mejor_jugador
                and ganadores_extra.mejor_jugador == extra_prediction.mejor_jugador
                else 0
            )
            extra_items.append(
                {
                    "label": "Mejor jugador",
                    "valor": extra_prediction.mejor_jugador or "No predicho",
                    "puntos": mejor_jugador_puntos,
                }
            )
            puntos_extra += mejor_jugador_puntos

            mejor_joven_puntos = (
                PUNTOS_EXTRA_ACIERTO
                if ganadores_extra.mejor_jugador_joven
                and extra_prediction.mejor_jugador_joven
                and ganadores_extra.mejor_jugador_joven == extra_prediction.mejor_jugador_joven
                else 0
            )
            extra_items.append(
                {
                    "label": "Mejor jugador joven",
                    "valor": extra_prediction.mejor_jugador_joven or "No predicho",
                    "puntos": mejor_joven_puntos,
                }
            )
            puntos_extra += mejor_joven_puntos

            semifinalistas_pred = extra_prediction.semifinalistas or []
            acertadas_semis = [
                equipo
                for equipo in semifinalistas_pred
                if equipo and equipo in (ganadores_extra.semifinalistas or [])
            ]
            extra_items.append(
                {
                    "label": "Semifinalistas",
                    "valor": ", ".join(semifinalistas_pred) or "No predicho",
                    "puntos": len(acertadas_semis) * 2,
                }
            )
            puntos_extra += len(acertadas_semis) * 2

            finalistas_pred = extra_prediction.finalistas or []
            acertadas_finalistas = [
                equipo
                for equipo in finalistas_pred
                if equipo and equipo in (ganadores_extra.finalistas or [])
            ]
            extra_items.append(
                {
                    "label": "Finalistas",
                    "valor": ", ".join(finalistas_pred) or "No predicho",
                    "puntos": len(acertadas_finalistas) * 2,
                }
            )
            puntos_extra += len(acertadas_finalistas) * 2

            ganador_puntos = (
                5
                if ganadores_extra.ganador_mundial
                and extra_prediction.ganador_mundial
                and ganadores_extra.ganador_mundial == extra_prediction.ganador_mundial
                else 0
            )
            extra_items.append(
                {
                    "label": "Ganador del mundial",
                    "valor": extra_prediction.ganador_mundial or "No predicho",
                    "puntos": ganador_puntos,
                }
            )
            puntos_extra += ganador_puntos
        else:
            extra_items.extend(
                [
                    {
                        "label": "Mejor jugador",
                        "valor": extra_prediction.mejor_jugador or "No predicho",
                        "puntos": None,
                    },
                    {
                        "label": "Mejor jugador joven",
                        "valor": extra_prediction.mejor_jugador_joven or "No predicho",
                        "puntos": None,
                    },
                    {
                        "label": "Semifinalistas",
                        "valor": ", ".join(extra_prediction.semifinalistas or []) or "No predicho",
                        "puntos": None,
                    },
                    {
                        "label": "Finalistas",
                        "valor": ", ".join(extra_prediction.finalistas or []) or "No predicho",
                        "puntos": None,
                    },
                    {
                        "label": "Ganador del mundial",
                        "valor": extra_prediction.ganador_mundial or "No predicho",
                        "puntos": None,
                    },
                ]
            )

    total = puntos_partidos + puntos_ruleta + puntos_extra
    return {
        "total": total,
        "puntos_partidos": puntos_partidos,
        "puntos_ruleta": puntos_ruleta,
        "puntos_extra": puntos_extra,
        "predicciones": detalle_partidos,
        "ruleta_items": roulette_items,
        "extra_items": extra_items,
        "extra_definido": bool(ganadores_extra),
    }


def puntos_usuario_partido(usuario, partido: Match) -> int:
    try:
        pred = Prediction.objects.get(usuario=usuario, partido=partido)
    except Prediction.DoesNotExist:
        return 0
    return puntos_prediccion(pred, partido)


def puntos_totales_usuario(usuario) -> int:
    return detalle_puntos_usuario(usuario)["total"]


def ranking_usuarios():
    usuarios = User.objects.filter(is_active=True).order_by("username")
    filas = []
    for usuario in usuarios:
        filas.append(
            {
                "usuario": usuario,
                "puntos": puntos_totales_usuario(usuario),
            }
        )
    filas.sort(key=lambda x: (-x["puntos"], x["usuario"].username.lower()))
    return filas
