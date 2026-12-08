import json

from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType
from django.core import serializers
from django.core.management import call_command
from django.db import transaction

from .registry import module_configs

# Les permissions d'un module sont des permissions Django rattachées à un type de contenu
# "<module>.module" : user.has_perm("<module>.<codename>") fonctionne comme pour un modèle.

def module_content_type(name):
    content_type, _ = ContentType.objects.get_or_create(app_label=name, model="module")
    return content_type

@transaction.atomic
def sync_module(config):
    from voxeling_main.models import InstalledModule

    manifest = config.manifest
    installed, created = InstalledModule.objects.get_or_create(
        name=manifest["name"],
        defaults={"version": manifest["version"]}
    )
    if not created and installed.version != manifest["version"]:
        installed.version = manifest["version"]
        installed.save(update_fields=["version", "updated_at"])

    content_type = module_content_type(manifest["name"])
    declared = {permission["codename"]: permission for permission in manifest["permissions"]}

    for codename, declaration in declared.items():
        permission, permission_created = Permission.objects.get_or_create(
            content_type=content_type,
            codename=codename,
            defaults={"name": declaration["label"][:255]}
        )
        if not permission_created and permission.name != declaration["label"][:255]:
            permission.name = declaration["label"][:255]
            permission.save(update_fields=["name"])
        # Rôles par défaut : seulement à la création, ensuite c'est l'administrateur qui choisit
        if permission_created:
            for group_name in declaration["default_groups"]:
                Group.objects.get_or_create(name=group_name)[0].permissions.add(permission)

    # Une permission retirée du manifeste disparaît
    Permission.objects.filter(content_type=content_type).exclude(codename__in=declared).delete()
    return installed, created

def sync_modules(**kwargs):
    # Appelé après chaque "manage.py migrate" : installe ou met à jour les modules de GESTIONARA_MODULES
    return [sync_module(config) for config in module_configs() if config.manifest]

def export_module_data(config):
    # Toutes les lignes des modèles du module, au format de "manage.py loaddata"
    objects = [obj for model in config.get_models() for obj in model.objects.all()]
    return json.loads(serializers.serialize("json", objects))

def uninstall_module(config, export_path=None):
    from voxeling_main.models import InstalledModule, ModuleTaskRun

    name = config.module_name
    if export_path:
        with open(export_path, "w", encoding="utf-8") as export:
            json.dump(export_module_data(config), export, ensure_ascii=False, indent=2)

    # Les migrations du module sont jouées à l'envers : ses tables disparaissent
    if config.models_module is not None:
        call_command("migrate", config.label, "zero", interactive=False, verbosity=0)

    with transaction.atomic():
        ContentType.objects.filter(app_label=name).delete()
        InstalledModule.objects.filter(name=name).delete()
        ModuleTaskRun.objects.filter(module=name).delete()
