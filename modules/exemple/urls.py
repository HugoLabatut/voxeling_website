"""
-> Gestionara - urls.py
-> Example module: API and public URLs
-> Copyright (c) Voxeling. All rights reserved.
"""

from django.urls import path

from . import views

# API, under /api/gestionara/modules/exemple/
urlpatterns = [
    path("resume/", views.resume, name="resume"),
    path("annonces/", views.annonces, name="annonces"),
    path("annonces/<int:annonce_id>/", views.annonce_detail, name="annonce-detail"),
]

# Public pages, under /exemple/ (and /en/exemple/)
site_urlpatterns = [
    path("", views.liste_publique, name="liste"),
]
