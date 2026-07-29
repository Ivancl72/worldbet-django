from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("quiniela.urls")),
]

admin.site.site_header = "WORLDBET — Admin"
admin.site.site_title = "WORLDBET"
admin.site.index_title = "Partidos, resultados y usuarios"
