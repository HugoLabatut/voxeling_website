from django.urls import path

from . import views

# API, montée sous /api/gestionara/modules/exemple/
urlpatterns = [
    path("resume/", views.resume, name="resume"),
    path("annonces/", views.annonces, name="annonces"),
    path("annonces/<int:annonce_id>/", views.annonce_detail, name="annonce-detail"),
]

# Pages publiques, montées sous /exemple/ (et /en/exemple/)
site_urlpatterns = [
    path("", views.liste_publique, name="liste"),
]
