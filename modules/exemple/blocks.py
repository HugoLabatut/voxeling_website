"""
-> Gestionara - blocks.py
-> Example module: announcements block
-> Copyright (c) Voxeling. All rights reserved.
"""

from voxeling_main.modules import BlockError, ModuleBlock
from .models import Annonce

STYLES = ("info", "alerte")


def clean_annonces(data):
    # Keep only the fields we know
    style = data.get("style", "info")
    if style not in STYLES:
        raise BlockError("Le style d'une annonce est « info » ou « alerte ».")
    nombre = data.get("nombre", 3)
    if not isinstance(nombre, int) or isinstance(nombre, bool) or not 1 <= nombre <= 10:
        raise BlockError("Affichez entre 1 et 10 annonces.")
    return {"style": style, "nombre": nombre}


def display_annonces(data):
    # Evaluated on every page view: past announcements disappear on their own
    annonces = list(Annonce.en_cours()[:data["nombre"]])
    if not annonces:
        return None
    return {**data, "annonces": annonces}


BLOCKS = [
    ModuleBlock(
        name="annonces",
        label="Annonces en cours",
        template="exemple/bloc_annonces.html",
        clean=clean_annonces,
        display=display_annonces,
        in_columns=True,
    ),
]
