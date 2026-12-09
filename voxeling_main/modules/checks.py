"""
-> Gestionara - checks.py
-> Django checks of installed modules
-> Copyright (c) Voxeling. All rights reserved.
"""

from django.conf import settings
from django.core.checks import Error, register

from voxeling_main.version import GESTIONARA_VERSION
from .manifest import parse_version
from .registry import module_configs

# Runs on check, runserver and migrate: a badly declared module blocks startup

@register()
def check_modules(app_configs=None, **kwargs):
    errors = []
    configs = module_configs()
    loaded = {config.module_name for config in configs}

    for name in settings.GESTIONARA_MODULES:
        if name not in loaded:
            errors.append(Error(
                f"Le module « {name} » de GESTIONARA_MODULES ne se charge pas comme un module.",
                hint=f"Son apps.py doit déclarer une classe héritant de voxeling_main.modules.ModuleConfig, avec name = \"modules.{name}\".",
                id="gestionara.E001",
            ))

    for config in configs:
        if config.manifest is None:
            errors.append(Error(config.manifest_error, obj=config.name, id="gestionara.E002"))
            continue
        manifest = config.manifest
        if parse_version(manifest["gestionara"]) > parse_version(GESTIONARA_VERSION):
            errors.append(Error(
                f"Le module « {manifest['name']} » demande Gestionara {manifest['gestionara']} ou plus (installé : {GESTIONARA_VERSION}).",
                id="gestionara.E003",
            ))
        for dependency in manifest["dependencies"]:
            if dependency not in loaded:
                errors.append(Error(
                    f"Le module « {manifest['name']} » a besoin du module « {dependency} ».",
                    hint=f"Ajoutez « {dependency} » à GESTIONARA_MODULES.",
                    id="gestionara.E004",
                ))
        block_names = [block.name for block in config.blocks]
        if len(block_names) != len(set(block_names)):
            errors.append(Error(f"Le module « {manifest['name']} » déclare deux blocs du même nom.", id="gestionara.E005"))
        task_names = [task.name for task in config.tasks]
        if len(task_names) != len(set(task_names)):
            errors.append(Error(f"Le module « {manifest['name']} » déclare deux tâches du même nom.", id="gestionara.E006"))

    return errors
