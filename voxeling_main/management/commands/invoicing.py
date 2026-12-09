"""
-> Gestionara - invoicing.py
-> Command: invoicing key and sync
-> Copyright (c) Voxeling. All rights reserved.
"""

from django.core.management.base import BaseCommand

from voxeling_main.invoicing.crypto import generate_key
from voxeling_main.invoicing.services import sync_all

class Command(BaseCommand):
    help = "Facturation électronique : suivi des factures et clé de chiffrement."

    def add_arguments(self, parser):
        actions = parser.add_subparsers(dest="action", required=True)
        actions.add_parser("sync", help="Statuts des factures émises et factures reçues (cron toutes les 15 minutes).")
        actions.add_parser("generate-key", help="Nouvelle clé pour GESTIONARA_ENCRYPTION_KEY.")

    def handle(self, *args, **options):
        if options["action"] == "generate-key":
            # Keep it secret, and never change it once platforms are connected
            self.stdout.write(generate_key())
            return
        result = sync_all()
        self.stdout.write(
            f"{result['refreshed']} facture(s) actualisée(s), {result['failed']} en erreur, "
            f"{result['received']} facture(s) reçue(s)."
        )
