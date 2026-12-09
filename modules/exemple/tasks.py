"""
-> Gestionara - tasks.py
-> Example module: scheduled tasks
-> Copyright (c) Voxeling. All rights reserved.
"""

from datetime import timedelta

from django.utils import timezone

from voxeling_main.modules import ModuleTask
from .models import Annonce


def desactiver_annonces_passees():
    Annonce.objects.filter(active=True, fin__lt=timezone.localdate()).update(active=False)


TASKS = [
    ModuleTask(name="desactiver_annonces_passees", run=desactiver_annonces_passees, every=timedelta(hours=1)),
]
