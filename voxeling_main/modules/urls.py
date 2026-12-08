from importlib import import_module

from django.urls import include, path
from django.utils.module_loading import module_has_submodule

from .registry import module_configs

# Le urls.py d'un module peut définir :
#   urlpatterns       -> API, sous /api/gestionara/modules/<nom>/
#   site_urlpatterns  -> pages publiques, sous /<nom>/ (et /en/<nom>/)

def _module_urls(attribute):
    patterns = []
    for config in module_configs():
        if not config.manifest or not module_has_submodule(config.module, "urls"):
            continue
        urls = import_module(f"{config.name}.urls")
        module_patterns = getattr(urls, attribute, None)
        if module_patterns:
            patterns.append((config.module_name, module_patterns))
    return patterns

def module_api_urlpatterns():
    return [
        path(f"api/gestionara/modules/{name}/", include((patterns, name), namespace=name))
        for name, patterns in _module_urls("urlpatterns")
    ]

def module_site_urlpatterns():
    return [
        path(f"{name}/", include((patterns, f"{name}-site"), namespace=f"{name}-site"))
        for name, patterns in _module_urls("site_urlpatterns")
    ]
