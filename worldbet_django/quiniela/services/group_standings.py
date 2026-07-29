from copy import deepcopy

from quiniela.data.groups import MUNDIAL_GROUPS
from quiniela.models import Match
from quiniela.team_flags import flag_url_for_team

# Nombres en partidos que difieren del listado de grupos
TEAM_ALIASES: dict[str, str] = {
    "Bosnia": "Bosnia y Herzegovina",
}


def normalizar_equipo(nombre: str) -> str:
    nombre = nombre.strip()
    return TEAM_ALIASES.get(nombre, nombre)


def _stats_vacio() -> dict:
    return {
        "pj": 0,
        "pg": 0,
        "pe": 0,
        "pp": 0,
        "gf": 0,
        "gc": 0,
        "pts": 0,
    }


def _registrar_resultado(stats: dict, local: str, visitante: str, gl: int, gv: int):
    if local not in stats or visitante not in stats:
        return

    for eq in (local, visitante):
        stats[eq]["pj"] += 1

    stats[local]["gf"] += gl
    stats[local]["gc"] += gv
    stats[visitante]["gf"] += gv
    stats[visitante]["gc"] += gl

    if gl > gv:
        stats[local]["pg"] += 1
        stats[local]["pts"] += 3
        stats[visitante]["pp"] += 1
    elif gl < gv:
        stats[visitante]["pg"] += 1
        stats[visitante]["pts"] += 3
        stats[local]["pp"] += 1
    else:
        stats[local]["pe"] += 1
        stats[visitante]["pe"] += 1
        stats[local]["pts"] += 1
        stats[visitante]["pts"] += 1


def calcular_clasificacion_grupos() -> list[dict]:
    """
    Clasificación por grupo según resultados reales en BBDD.
    Puntos: 3 victoria, 1 empate, 0 derrota.
    """
    stats_global: dict[str, dict] = {}
    for grupo in MUNDIAL_GROUPS:
        for equipo in grupo["equipos"]:
            stats_global[equipo] = _stats_vacio()

    partidos = Match.objects.filter(
        goles_local_real__isnull=False,
        goles_visitante_real__isnull=False,
    )

    for partido in partidos:
        local = normalizar_equipo(partido.equipo_local)
        visitante = normalizar_equipo(partido.equipo_visitante)
        _registrar_resultado(
            stats_global,
            local,
            visitante,
            partido.goles_local_real,
            partido.goles_visitante_real,
        )

    resultado = []
    for grupo in MUNDIAL_GROUPS:
        filas = []
        for equipo in grupo["equipos"]:
            s = stats_global[equipo]
            filas.append(
                {
                    "nombre": equipo,
                    "flag_url": flag_url_for_team(equipo, width=40),
                    "pj": s["pj"],
                    "pg": s["pg"],
                    "pe": s["pe"],
                    "pp": s["pp"],
                    "gf": s["gf"],
                    "gc": s["gc"],
                    "dg": s["gf"] - s["gc"],
                    "pts": s["pts"],
                }
            )

        filas.sort(key=lambda x: (-x["pts"], -x["dg"], -x["gf"], x["nombre"]))

        for pos, fila in enumerate(filas, start=1):
            fila["posicion"] = pos

        resultado.append(
            {
                "id": grupo["id"],
                "nombre": grupo["nombre"],
                "equipos": filas,
            }
        )

    return resultado
