from django.apps import AppConfig
from django.db.models.signals import post_migrate


class VoxelingMainConfig(AppConfig):
    name = 'voxeling_main'

    def ready(self):
        from .modules import checks  # noqa: F401 (enregistre les vérifications des modules)
        from .modules.sync import sync_modules
        # Après "manage.py migrate" : modules installés ou mis à jour, permissions créées
        post_migrate.connect(sync_modules, sender=self, dispatch_uid="gestionara-sync-modules")
