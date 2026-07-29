from django.urls import path

from quiniela import views

app_name = "quiniela"

urlpatterns = [
    path("", views.landing, name="landing"),
    path("portada/", views.portada, name="portada"),
    path("login/", views.QuinielaLoginView.as_view(), name="login"),
    path("logout/", views.QuinielaLogoutView.as_view(), name="logout"),
    path("dashboard/", views.dashboard, name="dashboard"),
    path("dashboard/panel/", views.dashboard_panel_ajax, name="dashboard_panel_ajax"),
    path("ranking/", views.ranking, name="ranking"),
    path("ranking/<int:user_id>/", views.ranking_profile, name="ranking_profile"),
    path("resultados/", views.resultados, name="resultados"),
    path("admin-panel/", views.admin_panel, name="admin_panel"),
    path("roulette/spin/", views.roulette_spin, name="roulette_spin"),
    path("extra-points/", views.extra_points, name="extra_points"),
]
