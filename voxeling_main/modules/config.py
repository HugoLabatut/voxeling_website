from importlib import import_module
from pathlib import Path

from django.apps import AppConfig
from django.utils.module_loading import module_has_submodule

from .manifest import ManifestError, read_manifest

class ModuleConfig(AppConfig):
    # Configuration commune des modules : le module en hérite dans son apps.py
    default_auto_field = "django.db.models.BigAutoField"
    is_gestionara_module = True
    # Django choisit la configuration du module (sa sous-classe), pas cette classe importée dans apps.py
    default = False

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        cls.default = True

    def __init__(self, app_name, app_module):
        super().__init__(app_name, app_module)
        try:
            self.manifest = read_manifest(self.path)
        except ManifestError as error:
            # Signalé par les vérifications de Django (manage.py check), voir checks.py
            self.manifest = None
            self.manifest_error = str(error)
        else:
            self.manifest_error = None
            self.label = self.manifest["name"]
            self.verbose_name = self.manifest["label"]
        self.blocks = []
        self.tasks = []

    def ready(self):
        # blocks.py et tasks.py sont facultatifs : BLOCKS et TASKS y sont des listes
        if module_has_submodule(self.module, "blocks"):
            self.blocks = list(getattr(import_module(f"{self.name}.blocks"), "BLOCKS", []))
        if module_has_submodule(self.module, "tasks"):
            self.tasks = list(getattr(import_module(f"{self.name}.tasks"), "TASKS", []))

    @property
    def site_stylesheet(self):
        # static/<nom>/site.css : chargé sur toutes les pages du site quand le module est activé
        path = f"{self.module_name}/site.css"
        return path if (Path(self.path) / "static" / path).exists() else None

    @property
    def module_name(self):
        return self.manifest["name"] if self.manifest else self.name.rsplit(".", 1)[-1]
