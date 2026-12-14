"""
-> Gestionara - blocks.py
-> TaskActive module: page editor blocks (waitlist and simulator)
-> Copyright (c) Voxeling. All rights reserved.
"""

from voxeling_main.modules import BlockError, ModuleBlock
from .models import RatePeriod
from .signup import fresh_token

ACTIVITIES = [value for value, _ in RatePeriod.ACTIVITIES]


def clean_text(data, key, default, label, max_length):
    value = data.get(key, default)
    if not isinstance(value, str):
        raise BlockError(f"{label} doit être un texte.")
    value = value.strip()
    if len(value) == 0:
        raise BlockError(f"{label} ne peut pas être vide.")
    if len(value) > max_length:
        raise BlockError(f"{label} doit faire {max_length} caractères au plus.")
    return value


def clean_int(data, key, default, label, minimum, maximum):
    value = data.get(key, default)
    # bool is an int in Python: True must not pass for 1
    if not isinstance(value, int) or isinstance(value, bool) or not minimum <= value <= maximum:
        raise BlockError(f"{label} doit être un nombre entre {minimum} et {maximum}.")
    return value


# Waitlist: same fields as ListeAttenteBlockData (front/types.ts)

def clean_liste_attente(data):
    titre = clean_text(data, "titre", "Soyez prévenu de la sortie de TaskActive", "Le titre", 120)
    bouton = clean_text(data, "bouton", "M'inscrire", "Le texte du bouton", 40)
    return {"titre": titre, "bouton": bouton}


def display_liste_attente(data):
    # A fresh anti-spam token on every display
    return {**data, "started": fresh_token()}


# Simulator: same fields as SimulateurBlockData (front/types.ts)

def clean_simulateur(data):
    titre = clean_text(data, "titre", "Combien gagnez-vous vraiment ?", "Le titre", 120)
    activite = data.get("activite", "BNC_SSI")
    if activite not in ACTIVITIES:
        raise BlockError("Choisissez une activité de la liste.")
    taux_horaire = clean_int(data, "taux_horaire", 45, "Le taux horaire", 1, 2000)
    return {"titre": titre, "activite": activite, "taux_horaire": taux_horaire}


BLOCKS = [
    ModuleBlock(
        name="liste_attente",
        label="TaskActive : liste d'attente",
        template="taskactive/bloc_liste_attente.html",
        clean=clean_liste_attente,
        display=display_liste_attente,
        in_columns=True,
    ),
    ModuleBlock(
        name="simulateur",
        label="TaskActive : simulateur de revenu net",
        template="taskactive/bloc_simulateur.html",
        clean=clean_simulateur,
        in_columns=False,
    ),
]
