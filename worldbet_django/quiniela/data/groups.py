"""Grupos del Mundial 2026 (fase de grupos)."""

MUNDIAL_GROUPS: list[dict] = [
    {"id": "A", "nombre": "Grupo A", "equipos": ["México", "Sudáfrica", "Corea del Sur", "República Checa"]},
    {"id": "B", "nombre": "Grupo B", "equipos": ["Canadá", "Bosnia y Herzegovina", "Catar", "Suiza"]},
    {"id": "C", "nombre": "Grupo C", "equipos": ["Brasil", "Marruecos", "Haití", "Escocia"]},
    {"id": "D", "nombre": "Grupo D", "equipos": ["Estados Unidos", "Paraguay", "Australia", "Turquía"]},
    {"id": "E", "nombre": "Grupo E", "equipos": ["Alemania", "Curazao", "Costa de Marfil", "Ecuador"]},
    {"id": "F", "nombre": "Grupo F", "equipos": ["Países Bajos", "Japón", "Suecia", "Túnez"]},
    {"id": "G", "nombre": "Grupo G", "equipos": ["Bélgica", "Egipto", "Irán", "Nueva Zelanda"]},
    {"id": "H", "nombre": "Grupo H", "equipos": ["España", "Cabo Verde", "Arabia Saudí", "Uruguay"]},
    {"id": "I", "nombre": "Grupo I", "equipos": ["Francia", "Senegal", "Irak", "Noruega"]},
    {"id": "J", "nombre": "Grupo J", "equipos": ["Argentina", "Argelia", "Austria", "Jordania"]},
    {"id": "K", "nombre": "Grupo K", "equipos": ["Portugal", "RD Congo", "Uzbekistán", "Colombia"]},
    {"id": "L", "nombre": "Grupo L", "equipos": ["Inglaterra", "Croacia", "Ghana", "Panamá"]},
]

ALL_GROUP_TEAMS: frozenset[str] = frozenset(
    equipo for g in MUNDIAL_GROUPS for equipo in g["equipos"]
)
