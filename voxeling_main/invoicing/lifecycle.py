"""
-> Gestionara - lifecycle.py
-> E-invoice lifecycle statuses
-> Copyright (c) Voxeling. All rights reserved.
"""

# French e-invoicing standard, codes 200 to 214
LIFECYCLE_LABELS = {
    200: "Déposée",
    201: "Émise par la plateforme",
    202: "Reçue par la plateforme",
    203: "Mise à disposition",
    204: "Prise en charge",
    205: "Approuvée",
    206: "Approuvée partiellement",
    207: "En litige",
    208: "Suspendue",
    209: "Complétée",
    210: "Refusée",
    211: "Paiement transmis",
    212: "Encaissée",
    213: "Rejetée",
    214: "Visée",
}

# The platform sends nothing after these
FINAL_CODES = {210, 212, 213}
# Statuses that need action
PROBLEM_CODES = {207, 208, 210, 213}

def event_label(code):
    return LIFECYCLE_LABELS.get(code, f"Statut {code}")
