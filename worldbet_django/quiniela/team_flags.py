"""Códigos ISO para banderas (flagcdn.com)."""

TEAM_FLAG_CODES: dict[str, str] = {
    "México": "mx",
    "Sudáfrica": "za",
    "Corea del Sur": "kr",
    "República Checa": "cz",
    "Canadá": "ca",
    "Bosnia y Herzegovina": "ba",
    "Bosnia": "ba",
    "Estados Unidos": "us",
    "Paraguay": "py",
    "Catar": "qa",
    "Suiza": "ch",
    "Brasil": "br",
    "Marruecos": "ma",
    "Haití": "ht",
    "Escocia": "gb-sct",
    "Australia": "au",
    "Turquía": "tr",
    "Alemania": "de",
    "Curazao": "cw",
    "Países Bajos": "nl",
    "Japón": "jp",
    "Costa de Marfil": "ci",
    "Ecuador": "ec",
    "Suecia": "se",
    "Túnez": "tn",
    "España": "es",
    "Cabo Verde": "cv",
    "Bélgica": "be",
    "Egipto": "eg",
    "Arabia Saudí": "sa",
    "Uruguay": "uy",
    "Irán": "ir",
    "Nueva Zelanda": "nz",
    "Francia": "fr",
    "Senegal": "sn",
    "Irak": "iq",
    "Noruega": "no",
    "Argentina": "ar",
    "Argelia": "dz",
    "Austria": "at",
    "Jordania": "jo",
    "Portugal": "pt",
    "RD Congo": "cd",
    "Uzbekistán": "uz",
    "Colombia": "co",
    "Inglaterra": "gb-eng",
    "Croacia": "hr",
    "Ghana": "gh",
    "Panamá": "pa",
}

DEFAULT_FLAG = "un"


def flag_code_for_team(team_name: str) -> str:
    return TEAM_FLAG_CODES.get(team_name.strip(), DEFAULT_FLAG)


def flag_url_for_team(team_name: str, width: int = 40) -> str:
    code = flag_code_for_team(team_name)
    return f"https://flagcdn.com/w{width}/{code}.png"
