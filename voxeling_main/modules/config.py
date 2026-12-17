"""
-> Gestionara - config.py
-> Base app configuration of a module
-> Copyright (c) Voxeling. All rights reserved.
"""

from importlib import import_module
from pathlib import Path

from django.apps import AppConfig
from django.utils.module_loading import module_has_submodule

from .manifest import ManifestError, read_manifest

class ModuleConfig(AppConfig):
    # Modules inherit from it in their apps.py
    default_auto_field = "django.db.models.BigAutoField"
    is_gestionara_module = True
    # Django picks the module's subclass, not this class imported in apps.py
    default = False

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        cls.default = True

    def __init__(self, app_name, app_module):
        super().__init__(app_name, app_module)
        try:
            self.manifest = read_manifest(self.path)
        except ManifestError as error:
            # Reported by Django checks, see checks.py
            self.manifest = None
            self.manifest_error = str(error)
        else:
            self.manifest_error = None
            self.label = self.manifest["name"]
            self.verbose_name = self.manifest["label"]
        self.blocks = []
        self.tasks = []

    def ready(self):
        # blocks.py and tasks.py are optional: BLOCKS and TASKS are lists there
        if module_has_submodule(self.module, "blocks"):
            self.blocks = list(getattr(import_module(f"{self.name}.blocks"), "BLOCKS", []))
        if module_has_submodule(self.module, "tasks"):
            self.tasks = list(getattr(import_module(f"{self.name}.tasks"), "TASKS", []))

    @property
    def site_stylesheet(self):
        # static/<name>/site.css: loaded on every site page when the module is enabled
        path = f"{self.module_name}/site.css"
        return path if (Path(self.path) / "static" / path).exists() else None

    @property
    def front_assets(self):
        # Prebuilt back office screens, loaded by Gestionara at runtime.
        # A module shipped with its front/ sources is compiled with Gestionara instead.
        root = Path(self.path)
        if (root / "front").is_dir():
            return None
        assets = {}
        for kind in ("js", "css"):
            path = f"{self.module_name}/front/index.{kind}"
            assets[kind] = path if (root / "static" / path).exists() else None
        return assets if assets["js"] else None

    @property
    def module_name(self):
        return self.manifest["name"] if self.manifest else self.name.rsplit(".", 1)[-1]
