"""
-> Gestionara - archive_stats.py
-> Command: aggregates and purges old statistics
-> Copyright (c) Voxeling. All rights reserved.
"""

from django.core.management.base import BaseCommand

from voxeling_main.analytics import archive_old_stats

class Command(BaseCommand):
    help = "Remplace les visites de plus de 13 mois par des totaux par jour (à lancer chaque nuit)."

    def handle(self, *args, **options):
        deleted = archive_old_stats()
        self.stdout.write(f"{deleted} ligne(s) brute(s) archivée(s).")
