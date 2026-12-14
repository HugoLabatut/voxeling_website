"""
-> Gestionara - tasks.py
-> TaskActive module: scheduled tasks
-> Copyright (c) Voxeling. All rights reserved.
"""

from datetime import timedelta

from django.utils import timezone

from voxeling_main.modules import ModuleTask
from .models import WaitlistEntry
from .signup import UNCONFIRMED_DAYS


def supprimer_inscriptions_non_confirmees():
    # GDPR: an address nobody confirmed is not kept (the e-mail announces the delay)
    limit = timezone.now() - timedelta(days=UNCONFIRMED_DAYS)
    WaitlistEntry.objects.filter(confirmed_at__isnull=True, created_at__lt=limit).delete()


TASKS = [
    ModuleTask(
        name="supprimer_inscriptions_non_confirmees",
        run=supprimer_inscriptions_non_confirmees,
        every=timedelta(hours=6),
    ),
]
