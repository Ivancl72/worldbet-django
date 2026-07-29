from collections import OrderedDict
from datetime import date
from typing import Literal

from quiniela.models import Match

DiaEstado = Literal["activo", "cerrado", "bloqueado"]

ROULETTE_DAYS = [
    date(2026, 6, 28),  # 28 de junio
    date(2026, 7, 8),   # 8 de julio
    date(2026, 7, 16),  # 16 de julio
]


def agrupar_partidos_por_dia(partidos) -> OrderedDict[date, list[Match]]:
    grupos: OrderedDict[date, list[Match]] = OrderedDict()
    for partido in partidos:
        dia = partido.fecha_hora.date()
        grupos.setdefault(dia, []).append(partido)
    return grupos


def dia_con_resultados_completos(partidos: list[Match]) -> bool:
    if not partidos:
        return False
    return all(p.resultado_cargado for p in partidos)


def obtener_dia_apuesta_activo(grupos: OrderedDict[date, list[Match]]) -> date | None:
    """
    Primer día (cronológico) cuyos partidos aún no tienen todos los resultados reales.
    Cuando un día se completa en el admin, se desbloquea el siguiente.
    """
    for dia, partidos in grupos.items():
        if not dia_con_resultados_completos(partidos):
            return dia
    return None


def obtener_dias_apuesta_activos(grupos: OrderedDict[date, list[Match]]) -> list[date]:
    """
    Devuelve los dos próximos días (cronológicos) cuyos partidos aún no tienen todos los resultados reales.
    Cuando un día se completa en el admin, se desbloquean los siguientes dos días.
    """
    dias_activos = []
    for dia, partidos in grupos.items():
        if not dia_con_resultados_completos(partidos):
            dias_activos.append(dia)
            if len(dias_activos) >= 2:
                break
    return dias_activos


def estado_del_dia(dia: date, dias_apuesta: list[date] | None) -> DiaEstado:
    if not dias_apuesta:
        return "cerrado"
    if dia < dias_apuesta[0]:
        return "cerrado"
    if dia in dias_apuesta:
        return "activo"
    return "bloqueado"


def puede_apostar_en_dia(dia: date, dias_apuesta: list[date] | None) -> bool:
    return dias_apuesta is not None and dia in dias_apuesta


def etiqueta_estado_dia(estado: DiaEstado) -> str:
    return {
        "activo": "Apuestas abiertas",
        "cerrado": "Jornada cerrada",
        "bloqueado": "Aún no disponible",
    }[estado]
