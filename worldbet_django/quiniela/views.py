from datetime import date

from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.views import LoginView, LogoutView
from django.core.exceptions import ValidationError
from django.http import JsonResponse
from django.shortcuts import redirect, render, get_object_or_404
from django.template.loader import render_to_string
from django.urls import reverse, reverse_lazy

from quiniela.forms import (
    KnockoutMatchResultForm,
    MatchResultForm,
    PrediccionesDiaCompletaForm,
    construir_formulario_dia,
    guardar_predicciones_dia,
    validar_pronosticos_dia_completos,
)
from quiniela.models import (
    ExtraPointsPrediction,
    ExtraPointsWinners,
    KnockoutMatch,
    KnockoutRound,
    Match,
    Prediction,
    RouletteResult,
)
import random
from quiniela.services.schedule import (
    agrupar_partidos_por_dia,
    etiqueta_estado_dia,
    estado_del_dia,
    obtener_dia_apuesta_activo,
    obtener_dias_apuesta_activos,
    puede_apostar_en_dia,
    ROULETTE_DAYS,
)
from quiniela.services.extra_players import (
    MEJOR_JUGADOR_OPTIONS,
    MEJOR_JUGADOR_JOVEN_OPTIONS,
    PUNTOS_EXTRA_ACIERTO,
)
from quiniela.data.groups import ALL_GROUP_TEAMS
from quiniela.services.group_standings import calcular_clasificacion_grupos
from quiniela.services.scoring import detalle_puntos_usuario, ranking_usuarios
from quiniela.team_flags import flag_url_for_team

User = get_user_model()

EXTRA_POINTS_DEADLINE = date(2026, 6, 11)


def portada(request):
    if request.user.is_authenticated:
        return redirect("quiniela:dashboard")
    return render(request, "quiniela/portada.html")


def landing(request):
    return redirect("quiniela:portada")


class QuinielaLoginView(LoginView):
    template_name = "quiniela/auth/login.html"
    redirect_authenticated_user = True


class QuinielaLogoutView(LogoutView):
    next_page = reverse_lazy("quiniela:portada")


def _es_peticion_ajax(request) -> bool:
    return request.headers.get("X-Requested-With") == "XMLHttpRequest"


def _valor_tarjeta(request, partido, pred, campo):
    if request.method == "POST":
        if partido.es_resultado_exacto:
            if campo == "goles_local":
                return request.POST.get(f"goles_local_{partido.id}", "")
            return request.POST.get(f"goles_visitante_{partido.id}", "")
        return request.POST.get(f"signo_{partido.id}", "")
    if not pred:
        return ""
    if campo == "goles_local":
        return pred.goles_local_prediccion if pred.goles_local_prediccion is not None else ""
    if campo == "goles_visitante":
        return (
            pred.goles_visitante_prediccion
            if pred.goles_visitante_prediccion is not None
            else ""
        )
    return pred.prediccion_1X2 or ""


def _construir_tarjetas(request, partidos_dia, predicciones, puede_apostar):
    tarjetas = []
    for partido in partidos_dia:
        pred = predicciones.get(partido.id)
        signo = _valor_tarjeta(request, partido, pred, "signo")
        gl = _valor_tarjeta(request, partido, pred, "goles_local")
        gv = _valor_tarjeta(request, partido, pred, "goles_visitante")
        tiene_pronostico = bool(signo) or (str(gl) != "" and str(gv) != "")
        tarjetas.append(
            {
                "partido": partido,
                "signo": signo,
                "goles_local": gl,
                "goles_visitante": gv,
                "tiene_pronostico": tiene_pronostico,
                "abierto_por_defecto": partido.es_resultado_exacto and puede_apostar,
                "puede_editar": puede_apostar,
                "flag_local": flag_url_for_team(partido.equipo_local),
                "flag_visitante": flag_url_for_team(partido.equipo_visitante),
            }
        )
    return tarjetas


def _dia_pronosticado_completo(partidos_dia, predicciones):
    if not partidos_dia:
        return False
    for partido in partidos_dia:
        pred = predicciones.get(partido.id)
        if not pred:
            return False
        if partido.es_resultado_exacto:
            if pred.goles_local_prediccion is None or pred.goles_visitante_prediccion is None:
                return False
        else:
            if not pred.prediccion_1X2:
                return False
    return True


@login_required
def dashboard(request):
    partidos = list(Match.objects.all())
    grupos = agrupar_partidos_por_dia(partidos)
    dias = list(grupos.keys())
    dias_apuesta_activos = obtener_dias_apuesta_activos(grupos)
    dia_apuesta_activo = dias_apuesta_activos[0] if dias_apuesta_activos else None

    dia_param = request.GET.get("dia")
    dia_vista = None
    es_roulette = dia_param in [f"roulette-{d.isoformat()}" for d in ROULETTE_DAYS]
    fecha_ruleta = None
    if es_roulette:
        # Extraer la fecha del parámetro
        for rd in ROULETTE_DAYS:
            if dia_param == f"roulette-{rd.isoformat()}":
                fecha_ruleta = rd
                dia_vista = rd
                break
    elif dia_param:
        try:
            y, m, d = map(int, dia_param.split("-"))
            dia_vista = date(y, m, d)
        except (ValueError, TypeError):
            dia_vista = None
    if dia_vista is None:
        dia_vista = dia_apuesta_activo or (dias[0] if dias else None)

    estado_vista = estado_del_dia(dia_vista, dias_apuesta_activos) if dia_vista and not es_roulette else "cerrado"
    puede_apostar = puede_apostar_en_dia(dia_vista, dias_apuesta_activos) and not es_roulette

    partidos_dia = grupos.get(dia_vista, []) if not es_roulette else []
    predicciones = {
        p.partido_id: p
        for p in Prediction.objects.filter(
            usuario=request.user,
            partido__in=partidos_dia,
        )
    }
    dia_completo = _dia_pronosticado_completo(partidos_dia, predicciones)
    puede_apostar = (
        puede_apostar_en_dia(dia_vista, dias_apuesta_activos)
        and not es_roulette
        and not dia_completo
    )

    form = None
    if request.method == "POST" and dia_vista:
        ajax = _es_peticion_ajax(request)

        def _respuesta_error(texto, status=400):
            if ajax:
                return JsonResponse({"ok": False, "error": texto}, status=status)
            messages.error(request, texto)
            return None

        if not puede_apostar:
            redir = _respuesta_error(
                "Esta jornada no admite apuestas. Solo puedes pronosticar las jornadas activas."
            )
            if redir:
                return redir
            return redirect(f"{reverse('quiniela:dashboard')}?dia={dia_vista.isoformat()}")

        FormClass = construir_formulario_dia(partidos_dia, predicciones, requeridos=True)
        form = FormClass(request.POST)
        if form.is_valid():
            faltantes = validar_pronosticos_dia_completos(
                partidos_dia, form.cleaned_data
            )
            if faltantes:
                redir = _respuesta_error(
                    f"Completa TODOS los partidos del día. Faltan {len(faltantes)}."
                )
            else:
                try:
                    PrediccionesDiaCompletaForm.asegurar_dia_completo(
                        partidos_dia, form.cleaned_data
                    )
                    guardar_predicciones_dia(
                        request.user, partidos_dia, form.cleaned_data
                    )
                    if ajax:
                        return JsonResponse(
                            {
                                "ok": True,
                                "redirect": (
                                    f"{reverse('quiniela:dashboard')}"
                                    f"?panel=bet&dia={dia_vista.isoformat()}"
                                ),
                            }
                        )
                    messages.success(
                        request,
                        f"¡SUERTE! Apuesta del {dia_vista.strftime('%d/%m/%Y')} registrada.",
                    )
                    return redirect(
                        f"{reverse('quiniela:dashboard')}?dia={dia_vista.isoformat()}"
                    )
                except ValidationError as exc:
                    redir = _respuesta_error(exc.messages[0])
                    if redir:
                        return redir
        elif ajax:
            return JsonResponse(
                {"ok": False, "error": "Revisa que todos los partidos estén completos."},
                status=400,
            )

    dias_nav = []
    for d in dias:
        estado = estado_del_dia(d, dias_apuesta_activos)
        dias_nav.append(
            {
                "fecha": d,
                "label": d.strftime("%a %d %b").capitalize(),
                "activo": d == dia_vista,
                "query": d.isoformat(),
                "count": len(grupos[d]),
                "estado": estado,
                "estado_label": etiqueta_estado_dia(estado),
                "es_jornada_apuesta": estado == "activo",
            }
        )

    # Agregar Roulette Days en sus fechas correspondientes (siempre visibles, pero solo disponibles en su fecha)
    from datetime import datetime
    hoy = datetime.now().date()
    labels = ["primera", "segunda", "tercera"]
    for i, rd in enumerate(ROULETTE_DAYS):
        roulette_result = RouletteResult.objects.filter(usuario=request.user, fecha_ruleta=rd).first()
        # Estado: bloqueado si no es el día aún, activo si es el día y no ha jugado, cerrado si ya jugó
        if hoy < rd:
            estado = "bloqueado"
            estado_label = f"Disponible el {rd.strftime('%d/%m')}"
            es_jornada_apuesta = False
        elif roulette_result:
            estado = "cerrado"
            estado_label = "Ya jugaste"
            es_jornada_apuesta = False
        else:
            estado = "activo"
            estado_label = "Gira la ruleta"
            es_jornada_apuesta = True

        dias_nav.append(
            {
                "fecha": rd,
                "label": f"🎰 Roulette Day ({labels[i]})",
                "activo": dia_param == f"roulette-{rd.isoformat()}",
                "query": f"roulette-{rd.isoformat()}",
                "count": 0,
                "estado": estado,
                "estado_label": estado_label,
                "es_jornada_apuesta": es_jornada_apuesta,
                "es_roulette": True,
            }
        )

    tarjetas = _construir_tarjetas(request, partidos_dia, predicciones, puede_apostar)
    total_dia = len(partidos_dia)
    pronosticados = sum(1 for t in tarjetas if t["tiene_pronostico"])

    panel = request.GET.get("panel", "bet")
    if panel not in ("bet", "grupos"):
        panel = "bet"

    grupos_clasificacion = (
        calcular_clasificacion_grupos() if panel == "grupos" else []
    )

    # Obtener resultado de ruleta si aplica
    roulette_result = None
    if es_roulette:
        roulette_result = RouletteResult.objects.filter(usuario=request.user, fecha_ruleta=fecha_ruleta).first()

    return render(
        request,
        "quiniela/dashboard.html",
        {
            "panel": panel,
            "grupos_clasificacion": grupos_clasificacion,
            "dias_nav": dias_nav,
            "dia_activo": dia_vista,
            "dia_apuesta_activo": dia_apuesta_activo,
            "estado_vista": estado_vista,
            "estado_vista_label": etiqueta_estado_dia(estado_vista),
            "puede_apostar": puede_apostar,
            "dia_completo": dia_completo,
            "dia_activo_label": dia_vista.strftime("%A %d de %B %Y").capitalize()
            if dia_vista and not es_roulette
            else ("🎰 Roulette Day" if es_roulette else ""),
            "tarjetas": tarjetas,
            "form": form,
            "total_dia": total_dia,
            "pronosticados": pronosticados,
            "es_roulette": es_roulette,
            "roulette_result": roulette_result,
            "fecha_ruleta": fecha_ruleta,
        },
    )


@login_required
def dashboard_panel_ajax(request):
    """Vista AJAX para cargar el contenido de un panel específico"""
    panel = request.GET.get("panel", "bet")
    if panel not in ("bet", "grupos"):
        panel = "bet"

    partidos = list(Match.objects.all())
    grupos = agrupar_partidos_por_dia(partidos)
    dias = list(grupos.keys())
    dias_apuesta_activos = obtener_dias_apuesta_activos(grupos)
    dia_apuesta_activo = dias_apuesta_activos[0] if dias_apuesta_activos else None

    dia_param = request.GET.get("dia")
    dia_vista = None
    if dia_param:
        try:
            y, m, d = map(int, dia_param.split("-"))
            dia_vista = date(y, m, d)
        except (ValueError, TypeError):
            dia_vista = None
    if dia_vista is None:
        dia_vista = dia_apuesta_activo or (dias[0] if dias else None)

    estado_vista = estado_del_dia(dia_vista, dias_apuesta_activos) if dia_vista else "cerrado"

    partidos_dia = grupos.get(dia_vista, [])
    predicciones = {
        p.partido_id: p
        for p in Prediction.objects.filter(
            usuario=request.user,
            partido__in=partidos_dia,
        )
    }
    dia_completo = _dia_pronosticado_completo(partidos_dia, predicciones)
    puede_apostar = puede_apostar_en_dia(dia_vista, dias_apuesta_activos) and not dia_completo

    dias_nav = []
    for d in dias:
        estado = estado_del_dia(d, dias_apuesta_activos)
        dias_nav.append(
            {
                "fecha": d,
                "label": d.strftime("%a %d %b").capitalize(),
                "activo": d == dia_vista,
                "query": d.isoformat(),
                "count": len(grupos[d]),
                "estado": estado,
                "estado_label": etiqueta_estado_dia(estado),
                "es_jornada_apuesta": estado == "activo",
            }
        )

    tarjetas = _construir_tarjetas(request, partidos_dia, predicciones, puede_apostar)
    total_dia = len(partidos_dia)
    pronosticados = sum(1 for t in tarjetas if t["tiene_pronostico"])

    grupos_clasificacion = calcular_clasificacion_grupos() if panel == "grupos" else []

    context = {
        "panel": panel,
        "grupos_clasificacion": grupos_clasificacion,
        "dias_nav": dias_nav,
        "dia_activo": dia_vista,
        "dia_apuesta_activo": dia_apuesta_activo,
        "estado_vista": estado_vista,
        "estado_vista_label": etiqueta_estado_dia(estado_vista),
        "puede_apostar": puede_apostar,
        "dia_completo": dia_completo,
        "dia_activo_label": dia_vista.strftime("%A %d de %B %Y").capitalize()
        if dia_vista
        else "",
        "tarjetas": tarjetas,
        "form": None,
        "total_dia": total_dia,
        "pronosticados": pronosticados,
    }

    if panel == "grupos":
        template = "quiniela/includes/panel_grupos.html"
    else:
        template = "quiniela/includes/panel_bet.html"

    html = render_to_string(template, context, request=request)
    return JsonResponse({"html": html, "panel": panel})


def _partidos_con_resultado_finalizado():
    return Match.objects.filter(
        goles_local_real__isnull=False,
        goles_visitante_real__isnull=False,
    )


def _eliminatorias_con_resultado_finalizado():
    return KnockoutMatch.objects.filter(
        goles_local_real__isnull=False,
        goles_visitante_real__isnull=False,
    )


FASES_ELIMINATORIA_RESULTADOS = (
    (KnockoutRound.R32, "16avos de Final"),
    (KnockoutRound.R16, "Octavos de Final"),
    (KnockoutRound.QF, "Cuartos de Final"),
    (KnockoutRound.SF, "Semifinales"),
    (KnockoutRound.F, "Final"),
)


@login_required
def resultados(request):
    """Resultados oficiales cargados por el admin (solo partidos finalizados)."""
    from quiniela.services.schedule import agrupar_partidos_por_dia

    partidos_grupos = _partidos_con_resultado_finalizado().order_by("fecha_hora")
    grupos_por_dia = agrupar_partidos_por_dia(list(partidos_grupos))

    eliminatorias = list(
        _eliminatorias_con_resultado_finalizado().order_by("match_id")
    )
    elim_por_fase = {codigo: [] for codigo, _ in FASES_ELIMINATORIA_RESULTADOS}
    for partido in eliminatorias:
        elim_por_fase.setdefault(partido.round, []).append(partido)

    fases_eliminatoria = [
        {
            "titulo": titulo,
            "partidos": elim_por_fase.get(codigo, []),
        }
        for codigo, titulo in FASES_ELIMINATORIA_RESULTADOS
    ]

    return render(
        request,
        "quiniela/resultados.html",
        {
            "grupos_por_dia": grupos_por_dia,
            "fases_eliminatoria": fases_eliminatoria,
        },
    )


@login_required
def ranking(request):
    filas = ranking_usuarios()
    podium = filas[:3]
    podium_slots = []
    if len(podium) > 1:
        podium_slots.append({"pos": 2, "fila": podium[1]})
    if podium:
        podium_slots.append({"pos": 1, "fila": podium[0]})
    if len(podium) > 2:
        podium_slots.append({"pos": 3, "fila": podium[2]})
    return render(
        request,
        "quiniela/ranking.html",
        {
            "filas": filas,
            "podium_slots": podium_slots,
            "premio_tier": filas[3:10],
            "resto": filas[10:],
        },
    )


@login_required
def ranking_profile(request, user_id):
    perfil = get_object_or_404(User, pk=user_id, is_active=True)
    detalle = detalle_puntos_usuario(perfil)
    return render(
        request,
        "quiniela/ranking_profile.html",
        {
            "perfil": perfil,
            "detalle": detalle,
        },
    )


def es_admin(usuario):
    return usuario.is_authenticated and usuario.is_staff


@user_passes_test(es_admin, login_url="quiniela:login")
@login_required
def admin_panel(request):
    """Panel de administración para ingresar resultados de partidos."""
    from quiniela.services.schedule import agrupar_partidos_por_dia
    from quiniela.services.extra_players import MEJOR_JUGADOR_OPTIONS, MEJOR_JUGADOR_JOVEN_OPTIONS
    from quiniela.data.groups import ALL_GROUP_TEAMS

    partidos = list(Match.objects.all().order_by("fecha_hora"))
    grupos = agrupar_partidos_por_dia(partidos)
    dias = list(grupos.keys())
    eliminatorias = KnockoutMatch.objects.all().order_by("match_id")
    
    # Obtener o crear ganadores de puntos extra
    ganadores_extra, _ = ExtraPointsWinners.objects.get_or_create()

    if request.method == "POST":
        dia_guardar = request.POST.get("dia_guardar")
        guardar_puntos_extra = request.POST.get("guardar_puntos_extra")
        
        # Procesar resultados de partidos normales (solo del día seleccionado si se especifica)
        if not guardar_puntos_extra:
            for partido in partidos:
                partido_dia = partido.fecha_hora.date()
                if dia_guardar and partido_dia.isoformat() != dia_guardar:
                    continue
                    
                gl_key = f"goles_local_{partido.id}"
                gv_key = f"goles_visitante_{partido.id}"
                if gl_key in request.POST and gv_key in request.POST:
                    gl = request.POST.get(gl_key)
                    gv = request.POST.get(gv_key)
                    if gl != "" and gv != "":
                        partido.goles_local_real = int(gl)
                        partido.goles_visitante_real = int(gv)
                        partido.save()

        # Procesar resultados de eliminatorias (solo si no se especifica un día específico ni puntos extra)
        if not dia_guardar and not guardar_puntos_extra:
            for elim in eliminatorias:
                gl_key = f"goles_local_ko_{elim.id}"
                gv_key = f"goles_visitante_ko_{elim.id}"
                if gl_key in request.POST and gv_key in request.POST:
                    gl = request.POST.get(gl_key)
                    gv = request.POST.get(gv_key)
                    if gl != "" and gv != "":
                        elim.goles_local_real = int(gl)
                        elim.goles_visitante_real = int(gv)
                        elim.save()

        # Procesar ganadores de puntos extra (solo si se especifica guardar_puntos_extra o si no se especifica nada)
        if guardar_puntos_extra or (not dia_guardar and not guardar_puntos_extra):
            ganadores_extra.mejor_jugador = request.POST.get("mejor_jugador")
            ganadores_extra.mejor_jugador_joven = request.POST.get("mejor_jugador_joven")
            semifinalistas = request.POST.getlist("semifinalistas")
            finalistas = request.POST.getlist("finalistas")
            ganadores_extra.ganador_mundial = request.POST.get("ganador_mundial")
            
            if len(semifinalistas) <= 4:
                ganadores_extra.semifinalistas = semifinalistas
            if len(finalistas) <= 2:
                ganadores_extra.finalistas = finalistas
            
            ganadores_extra.save()

        if guardar_puntos_extra:
            messages.success(request, "Puntos extra actualizados correctamente.")
        elif dia_guardar:
            messages.success(request, f"Resultados del día {dia_guardar} actualizados correctamente.")
        else:
            messages.success(request, "Resultados actualizados correctamente.")
        return redirect("quiniela:admin_panel")

    return render(
        request,
        "quiniela/admin_panel.html",
        {
            "grupos": grupos,
            "dias": dias,
            "eliminatorias": eliminatorias,
            "ganadores_extra": ganadores_extra,
            "mejor_jugador_options": MEJOR_JUGADOR_OPTIONS,
            "mejor_jugador_joven_options": MEJOR_JUGADOR_JOVEN_OPTIONS,
            "equipos_options": sorted(ALL_GROUP_TEAMS),
        },
    )


@login_required
def roulette_spin(request):
    """Vista para girar la ruleta y guardar el resultado."""
    if request.method != "POST":
        return JsonResponse({"ok": False, "error": "Método no permitido"}, status=405)

    # Obtener fecha del Roulette Day
    fecha_ruleta_str = request.POST.get("fecha_ruleta")
    if not fecha_ruleta_str:
        return JsonResponse({"ok": False, "error": "Fecha de ruleta no proporcionada"}, status=400)

    try:
        fecha_ruleta = date.fromisoformat(fecha_ruleta_str)
    except ValueError:
        return JsonResponse({"ok": False, "error": "Fecha de ruleta inválida"}, status=400)

    # Verificar que la fecha sea un Roulette Day válido
    if fecha_ruleta not in ROULETTE_DAYS:
        return JsonResponse({"ok": False, "error": "Fecha de ruleta no válida"}, status=400)

    # Verificar si el usuario ya ha girado la ruleta para esta fecha
    existing_result = RouletteResult.objects.filter(usuario=request.user, fecha_ruleta=fecha_ruleta).first()
    if existing_result:
        return JsonResponse({"ok": False, "error": "Ya has girado la ruleta para esta fecha"}, status=400)

    # Generar resultado aleatorio con igual probabilidad
    puntos = random.choice([-2, -1, 0, 1, 2])

    # Guardar resultado
    RouletteResult.objects.create(usuario=request.user, fecha_ruleta=fecha_ruleta, puntos=puntos)

    return JsonResponse({"ok": True, "puntos": puntos})


@login_required
def extra_points(request):
    """Vista para predicciones de puntos extra (mejor jugador, mejor jugador joven, semifinalistas, finalistas, ganador)."""
    prediction = ExtraPointsPrediction.objects.filter(usuario=request.user).first()

    if request.method == "POST":
        mejor_jugador = request.POST.get("mejor_jugador")
        mejor_jugador_joven = request.POST.get("mejor_jugador_joven")
        semifinalistas = request.POST.getlist("semifinalistas")
        finalistas = request.POST.getlist("finalistas")
        ganador_mundial = request.POST.get("ganador_mundial")

        # Validar límites
        if len(semifinalistas) != 4:
            messages.error(request, "Debes seleccionar exactamente 4 semifinalistas.")
            return redirect("quiniela:extra_points")
        if len(finalistas) != 2:
            messages.error(request, "Debes seleccionar exactamente 2 finalistas.")
            return redirect("quiniela:extra_points")

        # Validar que todas las secciones estén rellenadas
        if not mejor_jugador:
            messages.error(request, "Debes seleccionar el mejor jugador.")
            return redirect("quiniela:extra_points")
        if not mejor_jugador_joven:
            messages.error(request, "Debes seleccionar el mejor jugador joven.")
            return redirect("quiniela:extra_points")
        if not ganador_mundial:
            messages.error(request, "Debes seleccionar el ganador del mundial.")
            return redirect("quiniela:extra_points")

        # Si ya está completado, no permitir cambios
        if prediction and prediction.completado:
            messages.error(request, "Ya has completado tus predicciones. No puedes modificarlas.")
            return redirect("quiniela:extra_points")

        # Si el plazo ya expiró, no aceptar nuevos envíos
        if date.today() > EXTRA_POINTS_DEADLINE:
            messages.error(request, "El plazo para apostar puntos extra ha terminado. No puedes modificar tus predicciones.")
            return redirect("quiniela:extra_points")

        if prediction:
            # Actualizar predicción existente
            prediction.mejor_jugador = mejor_jugador
            prediction.mejor_jugador_joven = mejor_jugador_joven
            prediction.semifinalistas = semifinalistas
            prediction.finalistas = finalistas
            prediction.ganador_mundial = ganador_mundial
            prediction.completado = True
            prediction.save()
        else:
            # Crear nueva predicción
            ExtraPointsPrediction.objects.create(
                usuario=request.user,
                mejor_jugador=mejor_jugador,
                mejor_jugador_joven=mejor_jugador_joven,
                semifinalistas=semifinalistas,
                finalistas=finalistas,
                ganador_mundial=ganador_mundial,
                completado=True,
            )

        messages.success(request, "Tus predicciones de puntos extra han sido guardadas.")
        return redirect("quiniela:extra_points")

    extra_points_closed = date.today() > EXTRA_POINTS_DEADLINE
    allow_extra_points = not extra_points_closed and (not prediction or not prediction.completado)

    return render(
        request,
        "quiniela/extra_points.html",
        {
            "mejor_jugador_options": MEJOR_JUGADOR_OPTIONS,
            "mejor_jugador_joven_options": MEJOR_JUGADOR_JOVEN_OPTIONS,
            "equipos_options": sorted(ALL_GROUP_TEAMS),
            "prediction": prediction,
            "puntos_extra_acierto": PUNTOS_EXTRA_ACIERTO,
            "puntos_equipo_acierto": 2,
            "puntos_ganador_acierto": 5,
            "extra_points_closed": extra_points_closed,
            "allow_extra_points": allow_extra_points,
            "extra_points_deadline": EXTRA_POINTS_DEADLINE,
        },
    )
