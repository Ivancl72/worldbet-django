from django import template

from quiniela.team_flags import flag_url_for_team

register = template.Library()


@register.simple_tag
def flag_url(team_name: str, width: int = 40) -> str:
    return flag_url_for_team(team_name, width=width)
