"""
Cuadro eliminatorias Mundial 2026 — layout simétrico y emparejamientos oficiales.
"""

from __future__ import annotations

from quiniela.data.groups import MUNDIAL_GROUPS
from quiniela.models import KnockoutMatch, KnockoutRound
from quiniela.services.group_standings import calcular_clasificacion_grupos
from quiniela.team_flags import flag_url_for_team

# (local, visitante) — visitante puede ser código 3RD con pool de grupos
R32_FIXTURES: list[dict] = [
  # Bloque izquierdo P1–P8
    {"index": 1, "side": "left", "local": "1A", "visitante": "2B"},
    {"index": 2, "side": "left", "local": "1C", "visitante": "2F"},
    {"index": 3, "side": "left", "local": "1E", "visitante": "3RD", "third_pool": "ABCD"},
    {"index": 4, "side": "left", "local": "1I", "visitante": "3RD", "third_pool": "CDEF"},
    {"index": 5, "side": "left", "local": "2A", "visitante": "2B"},
    {"index": 6, "side": "left", "local": "1G", "visitante": "3RD", "third_pool": "AEHI"},
    {"index": 7, "side": "left", "local": "1K", "visitante": "3RD", "third_pool": "DEIJ"},
    {"index": 8, "side": "left", "local": "2D", "visitante": "2G"},
  # Bloque derecho P9–P16
    {"index": 9, "side": "right", "local": "1B", "visitante": "3RD", "third_pool": "EFGI"},
    {"index": 10, "side": "right", "local": "1F", "visitante": "2C"},
    {"index": 11, "side": "right", "local": "1H", "visitante": "2J"},
    {"index": 12, "side": "right", "local": "1J", "visitante": "2H"},
    {"index": 13, "side": "right", "local": "1D", "visitante": "3RD", "third_pool": "BEFI"},
    {"index": 14, "side": "right", "local": "1L", "visitante": "3RD", "third_pool": "EHIJ"},
    {"index": 15, "side": "right", "local": "2E", "visitante": "2I"},
    {"index": 16, "side": "right", "local": "2K", "visitante": "2L"},
]

R16_FEEDS = [
    (1, 2),
    (3, 4),
    (5, 6),
    (7, 8),
    (9, 10),
    (11, 12),
    (13, 14),
    (15, 16),
]

QF_FEEDS = [(1, 2), (3, 4), (5, 6), (7, 8)]
SF_FEEDS = [(1, 2), (3, 4)]


class BracketTeam:
    def __init__(
        self,
        placeholder: str,
        nombre: str | None = None,
        grupo: str | None = None,
        flag_url: str | None = None,
        definido: bool = False,
    ):
        self.placeholder = placeholder
        self.nombre = nombre
        self.grupo = grupo
        self.flag_url = flag_url
        self.definido = definido

    def display(self) -> str:
        if self.definido and self.nombre:
            return self.nombre
        return self.placeholder

    def to_dict(self) -> dict:
        return {
            "placeholder": self.placeholder,
            "nombre": self.nombre,
            "grupo": self.grupo,
            "flag_url": self.flag_url,
            "definido": self.definido,
            "display": self.display(),
        }


class BracketMatch:
    def __init__(
        self,
        id: str,
        round_key: str,
        round_label: str,
        index: int,
        local: BracketTeam,
        visitante: BracketTeam,
        side: str = "",
        feeds_from: tuple[str | None, str | None] = (None, None),
    ):
        self.id = id
        self.round_key = round_key
        self.round_label = round_label
        self.index = index
        self.local = local
        self.visitante = visitante
        self.side = side
        self.feeds_from = feeds_from
        self.goles_local: int | None = None
        self.goles_visitante: int | None = None
        self.ganador: str | None = None
        self.jugado = False

    def label(self) -> str:
        if self.round_key == KnockoutRound.F:
            return "Final"
        prefix = {"R32": "P", "R16": "O", "QF": "C", "SF": "S"}[self.round_key]
        return f"{prefix}{self.index}"

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "round_key": self.round_key,
            "round_label": self.round_label,
            "index": self.index,
            "label": self.label(),
            "side": self.side,
            "local": self.local.to_dict(),
            "visitante": self.visitante.to_dict(),
            "goles_local": self.goles_local,
            "goles_visitante": self.goles_visitante,
            "ganador": self.ganador,
            "jugado": self.jugado,
            "feeds_from": self.feeds_from,
        }


def _grupo_por_id(grupos_data: list[dict], gid: str) -> dict | None:
    for g in grupos_data:
        if g["id"] == gid:
            return g
    return None


def _equipo_en_posicion(grupo: dict, pos: int) -> BracketTeam | None:
    for eq in grupo["equipos"]:
        if eq["posicion"] == pos:
            definido = eq["pj"] > 0
            return BracketTeam(
                placeholder=f"{pos}.º{grupo['id']}",
                nombre=eq["nombre"] if definido else None,
                grupo=grupo["id"],
                flag_url=eq["flag_url"] if definido else None,
                definido=definido,
            )
    return None


def _parse_pos_grupo(code: str) -> tuple[int, str] | None:
    code = code.strip().upper()
    if len(code) < 2:
        return None
    return int(code[0]), code[1]


def _resolver_pos_grupo(code: str, grupos_data: list[dict]) -> BracketTeam:
    parsed = _parse_pos_grupo(code)
    if not parsed:
        return BracketTeam(placeholder=code)
    pos, gid = parsed
    grupo = _grupo_por_id(grupos_data, gid)
    if not grupo:
        return BracketTeam(placeholder=code, grupo=gid)
    return _equipo_en_posicion(grupo, pos) or BracketTeam(placeholder=code, grupo=gid)


def _mejores_terceros(grupos_data: list[dict]) -> list[dict]:
    terceros = []
    for grupo in grupos_data:
        fila = next((e for e in grupo["equipos"] if e["posicion"] == 3), None)
        if not fila:
            continue
        terceros.append(
            {
                "nombre": fila["nombre"],
                "grupo": grupo["id"],
                "flag_url": fila["flag_url"],
                "pts": fila["pts"],
                "dg": fila["dg"],
                "gf": fila["gf"],
                "pj": fila["pj"],
                "definido": fila["pj"] > 0,
            }
        )
    terceros.sort(key=lambda x: (-x["pts"], -x["dg"], -x["gf"], x["nombre"]))
    return terceros


def _placeholder_tercero(pool: str) -> str:
    grupos = "/".join(pool)
    return f"3º ({grupos})"


def _resolver_tercero_pool(
    pool: str,
    grupos_data: list[dict],
    asignados: set[str],
) -> BracketTeam:
    ph = _placeholder_tercero(pool)
    permitidos = set(pool)
    for entry in _mejores_terceros(grupos_data):
        g = entry["grupo"]
        if g in permitidos and g not in asignados and entry["definido"]:
            asignados.add(g)
            return BracketTeam(
                placeholder=ph,
                nombre=entry["nombre"],
                grupo=g,
                flag_url=entry["flag_url"],
                definido=True,
            )
    return BracketTeam(placeholder=ph)


def construir_dieciseisavos(grupos_data: list[dict]) -> list[BracketMatch]:
    partidos: list[BracketMatch] = []
    terceros_asignados: set[str] = set()

    for fx in R32_FIXTURES:
        local = _resolver_pos_grupo(fx["local"], grupos_data)
        if fx.get("visitante") == "3RD":
            visitante = _resolver_tercero_pool(
                fx["third_pool"], grupos_data, terceros_asignados
            )
        else:
            visitante = _resolver_pos_grupo(fx["visitante"], grupos_data)

        partidos.append(
            BracketMatch(
                id=f"R32-{fx['index']}",
                round_key=KnockoutRound.R32,
                round_label="Dieciseisavos",
                index=fx["index"],
                local=local,
                visitante=visitante,
                side=fx["side"],
            )
        )
    return partidos


def _ganador_partido(m: BracketMatch) -> BracketTeam | None:
    if not m.jugado or m.goles_local is None or m.goles_visitante is None:
        return None
    if m.goles_local > m.goles_visitante:
        return m.local
    if m.goles_visitante > m.goles_local:
        return m.visitante
    return None


def _aplicar_db(partido: BracketMatch) -> None:
    try:
        km = KnockoutMatch.objects.get(match_id=partido.id)
    except KnockoutMatch.DoesNotExist:
        return
    if km.equipo_local:
        partido.local = BracketTeam(
            placeholder=partido.local.placeholder,
            nombre=km.equipo_local,
            flag_url=flag_url_for_team(km.equipo_local, 32),
            definido=True,
        )
    if km.equipo_visitante:
        partido.visitante = BracketTeam(
            placeholder=partido.visitante.placeholder,
            nombre=km.equipo_visitante,
            flag_url=flag_url_for_team(km.equipo_visitante, 32),
            definido=True,
        )
    if km.resultado_cargado:
        partido.goles_local = km.goles_local_real
        partido.goles_visitante = km.goles_visitante_real
        partido.jugado = True
        partido.ganador = km.ganador


def _ganador_placeholder(match_id: str) -> str:
    rk, num = match_id.split("-", 1)
    labels = {"R32": "P", "R16": "O", "QF": "C", "SF": "S", "F": "F"}
    return f"Gan. {labels.get(rk, 'G')}{num}"


def _slot_ganador(prev: dict[str, BracketMatch], match_id: str) -> BracketTeam:
    ph = _ganador_placeholder(match_id)
    m = prev.get(match_id)
    if not m:
        return BracketTeam(placeholder=ph)
    g = _ganador_partido(m)
    if g and g.definido:
        return BracketTeam(
            placeholder=ph,
            nombre=g.nombre,
            grupo=g.grupo,
            flag_url=g.flag_url,
            definido=True,
        )
    return BracketTeam(placeholder=ph)


def _side_for_match(round_key: str, index: int) -> str:
    if round_key == KnockoutRound.R16:
        return "left" if index <= 4 else "right"
    if round_key == KnockoutRound.QF:
        return "left" if index <= 2 else "right"
    if round_key == KnockoutRound.SF:
        return "left" if index == 1 else "right"
    return ""


def _construir_ronda(
    prev_map: dict[str, BracketMatch],
    round_key: str,
    round_label: str,
    feeds: list[tuple[int, int]],
    prefix_prev: str,
) -> list[BracketMatch]:
    partidos = []
    for i, (a, b) in enumerate(feeds, start=1):
        fid_a = f"{prefix_prev}-{a}"
        fid_b = f"{prefix_prev}-{b}"
        p = BracketMatch(
            id=f"{round_key}-{i}",
            round_key=round_key,
            round_label=round_label,
            index=i,
            local=_slot_ganador(prev_map, fid_a),
            visitante=_slot_ganador(prev_map, fid_b),
            side=_side_for_match(round_key, i),
            feeds_from=(fid_a, fid_b),
        )
        _aplicar_db(p)
        partidos.append(p)
    return partidos


def _partidos_por_side(partidos: list[BracketMatch], side: str) -> list[BracketMatch]:
    return [p for p in partidos if p.side == side]


def _local_index(p: BracketMatch, side: str) -> int:
    """Índice 1–8 (r32) o 1–4 (r16) dentro del bloque izq./der."""
    if p.round_key == KnockoutRound.R32:
        return p.index if side == "left" else p.index - 8
    if p.round_key == KnockoutRound.R16:
        return p.index if side == "left" else p.index - 4
    if p.round_key == KnockoutRound.QF:
        return p.index if side == "left" else p.index - 2
    if p.round_key == KnockoutRound.SF:
        return 1
    return p.index


BRACKET_ROWS = 8  # filas base por ala (8 dieciseisavos)


def _grid_placement(round_key: str, local_index: int) -> tuple[int, int]:
    """Fila inicial (1-based) y span en cuadrícula de 8 filas."""
    if round_key == KnockoutRound.R32:
        return local_index, 1
    if round_key == KnockoutRound.R16:
        return (local_index - 1) * 2 + 1, 2
    if round_key == KnockoutRound.QF:
        return (local_index - 1) * 4 + 1, 4
    if round_key == KnockoutRound.SF:
        # Centrada entre los 2 cuartos (evita que “invada” toda el ala).
        return 4, 2
    return local_index, 1


def _grid_column(round_key: str, side: str) -> int:
    left_cols = {
        KnockoutRound.R32: 1,
        KnockoutRound.R16: 2,
        KnockoutRound.QF: 3,
        KnockoutRound.SF: 4,
    }
    right_cols = {
        KnockoutRound.SF: 1,
        KnockoutRound.QF: 2,
        KnockoutRound.R16: 3,
        KnockoutRound.R32: 4,
    }
    return (left_cols if side == "left" else right_cols).get(round_key, 1)


def _annotate_grid(partidos: list[BracketMatch], side: str) -> list[dict]:
    out = []
    for p in partidos:
        d = p.to_dict()
        li = _local_index(p, side)
        row, span = _grid_placement(p.round_key, li)
        d["grid_row"] = row
        d["grid_span"] = span
        d["grid_col"] = _grid_column(p.round_key, side)
        d["pair_role"] = ""
        if p.round_key in (KnockoutRound.R32, KnockoutRound.R16, KnockoutRound.QF):
            d["pair_role"] = "top" if li % 2 == 1 else "bottom"
        out.append(d)
    return out


def construir_cuadro_completo() -> dict:
    grupos_data = calcular_clasificacion_grupos()
    r32 = construir_dieciseisavos(grupos_data)
    for p in r32:
        _aplicar_db(p)

    r32_map = {p.id: p for p in r32}

    r16 = _construir_ronda(r32_map, KnockoutRound.R16, "Octavos", R16_FEEDS, "R32")
    r16_map = {p.id: p for p in r16}

    qf = _construir_ronda(r16_map, KnockoutRound.QF, "Cuartos", QF_FEEDS, "R16")
    qf_map = {p.id: p for p in qf}

    sf = _construir_ronda(qf_map, KnockoutRound.SF, "Semifinales", SF_FEEDS, "QF")
    sf_map = {p.id: p for p in sf}

    final_list = _construir_ronda(sf_map, KnockoutRound.F, "Final", [(1, 2)], "SF")
    final = final_list[0] if final_list else None

    r32_left = _partidos_por_side(r32, "left")
    r32_right = _partidos_por_side(r32, "right")

    r16_left = [p for p in r16 if p.index <= 4]
    r16_right = [p for p in r16 if p.index > 4]

    qf_left = [p for p in qf if p.index <= 2]
    qf_right = [p for p in qf if p.index > 2]

    sf_left = [p for p in sf if p.index == 1]
    sf_right = [p for p in sf if p.index == 2]

    grupos_con_datos = sum(
        1 for g in grupos_data if any(e["pj"] > 0 for e in g["equipos"])
    )

    def branch(side: str, r32_p, r16_p, qf_p, sf_p) -> dict:
        return {
            "side": side,
            "r32": _annotate_grid(r32_p, side),
            "r16": _annotate_grid(r16_p, side),
            "qf": _annotate_grid(qf_p, side),
            "sf": _annotate_grid(sf_p, side),
        }

    return {
        "grupos_con_datos": grupos_con_datos,
        "total_grupos": len(MUNDIAL_GROUPS),
        "left": branch("left", r32_left, r16_left, qf_left, sf_left),
        "right": branch("right", r32_right, r16_right, qf_right, sf_right),
        "final": final.to_dict() if final else None,
        "r32_all": [p.to_dict() for p in r32],
        "r16_all": [p.to_dict() for p in r16],
        "qf_all": [p.to_dict() for p in qf],
        "sf_all": [p.to_dict() for p in sf],
    }


def construir_fase_especifica(fase: str) -> dict:
    """Construye solo una fase específica del cuadro."""
    grupos_data = calcular_clasificacion_grupos()
    r32 = construir_dieciseisavos(grupos_data)
    for p in r32:
        _aplicar_db(p)

    r32_map = {p.id: p for p in r32}
    r16 = _construir_ronda(r32_map, KnockoutRound.R16, "Octavos", R16_FEEDS, "R32")
    for p in r16:
        _aplicar_db(p)
    r16_map = {p.id: p for p in r16}

    qf = _construir_ronda(r16_map, KnockoutRound.QF, "Cuartos", QF_FEEDS, "R16")
    for p in qf:
        _aplicar_db(p)
    qf_map = {p.id: p for p in qf}

    sf = _construir_ronda(qf_map, KnockoutRound.SF, "Semifinales", SF_FEEDS, "QF")
    for p in sf:
        _aplicar_db(p)
    sf_map = {p.id: p for p in sf}

    final_list = _construir_ronda(sf_map, KnockoutRound.F, "Final", [(1, 2)], "SF")
    final = final_list[0] if final_list else None
    if final:
        _aplicar_db(final)

    fase_map = {
        "r32": ([p.to_dict() for p in r32], "Dieciseisavos"),
        "r16": ([p.to_dict() for p in r16], "Octavos"),
        "qf": ([p.to_dict() for p in qf], "Cuartos"),
        "sf": ([p.to_dict() for p in sf], "Semifinales"),
        "f": ([final.to_dict()] if final else [], "Final"),
    }

    partidos, label = fase_map.get(fase, ([], ""))
    return {
        "partidos": partidos,
        "label": label,
        "fase": fase,
    }
