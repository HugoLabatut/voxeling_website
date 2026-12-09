"""
-> Gestionara - apps.py
-> App configuration and post-migrate hooks
-> Copyright (c) Voxeling. All rights reserved.
"""

from django.apps import AppConfig
from django.db.models.signals import post_migrate


class VoxelingMainConfig(AppConfig):
    name = 'voxeling_main'

    def ready(self):
        from .modules import checks  # noqa: F401 (registers module checks)
        from . import security  # noqa: F401 (registers login failure counting)
        from .modules.sync import sync_modules
        # After "manage.py migrate": install or update modules, create permissions
        post_migrate.connect(sync_modules, sender=self, dispatch_uid="gestionara-sync-modules")
