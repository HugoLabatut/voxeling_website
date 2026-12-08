from django.apps import apps

# Modules installés (présents dans GESTIONARA_MODULES) et état de chacun en base

def module_configs():
    return [config for config in apps.get_app_configs() if getattr(config, "is_gestionara_module", False)]

def get_module(name):
    for config in module_configs():
        if config.module_name == name:
            return config
    return None

def enabled_module_names():
    from voxeling_main.models import InstalledModule
    installed = {config.module_name for config in module_configs()}
    return set(InstalledModule.objects.filter(enabled=True, name__in=installed).values_list("name", flat=True))

def is_enabled(name):
    return name in enabled_module_names()

def module_blocks():
    # Tous les blocs déclarés par les modules installés, par type complet "<module>.<bloc>"
    return {
        f"{config.module_name}.{block.name}": (config.module_name, block)
        for config in module_configs()
        for block in config.blocks
    }
