"""
-> Gestionara - urls.py
-> TaskActive module: API and public URLs
-> Copyright (c) Voxeling. All rights reserved.
"""

from django.urls import path

from . import views

# API, under /api/gestionara/modules/taskactive/
urlpatterns = [
    path("resume/", views.resume, name="resume"),
    path("taux/", views.rate_periods, name="taux"),
    path("taux/<int:period_id>/", views.rate_period_detail, name="taux-detail"),
    path("seuils/", views.threshold_periods, name="seuils"),
    path("seuils/<int:period_id>/", views.threshold_period_detail, name="seuils-detail"),
    path("liste-attente/", views.waitlist, name="liste-attente"),
    path("liste-attente/export/", views.waitlist_export, name="liste-attente-export"),
    path("liste-attente/<int:entry_id>/", views.waitlist_entry_detail, name="liste-attente-detail"),
]

# Public pages, under /taskactive/ (and /en/taskactive/)
site_urlpatterns = [
    path("rates.json", views.rates_json, name="rates"),
    path("inscription/", views.inscription, name="inscription"),
    path("inscription/merci/", views.merci, name="merci"),
    path("confirmation/<str:token>/", views.confirmation, name="confirmation"),
    path("desinscription/<str:token>/", views.desinscription, name="desinscription"),
]
