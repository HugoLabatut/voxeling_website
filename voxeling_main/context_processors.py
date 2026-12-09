"""
-> Gestionara - context_processors.py
-> Template context: site style, menus and module styles
-> Copyright (c) Voxeling. All rights reserved.
"""

from django.utils import translation
from .models import MenuItem, SiteIdentity, SiteStyle
from .languages import language_links
from .modules.registry import enabled_module_names, module_configs

def site_menus(request):
    items = MenuItem.objects.select_related("page").filter(language=translation.get_language())
    return {
        "header_menu": [item for item in items if item.location == MenuItem.Location.HEADER and is_visible(item)],
        "footer_menu": [item for item in items if item.location == MenuItem.Location.FOOTER and is_visible(item)]
    }

def is_visible(item):
    # Links to unpublished pages are hidden
    return item.page is None or item.page.is_live()

def site_style(request):
    return {"site_style": SiteStyle.load(), "site_identity": SiteIdentity.load()}

def site_languages(request):
    return {
        "current_language": translation.get_language(),
        "language_links": language_links(request)
    }

def site_modules(request):
    configs = [config for config in module_configs() if config.manifest and config.site_stylesheet]
    if not configs:
        return {"module_stylesheets": []}
    enabled = enabled_module_names()
    return {"module_stylesheets": [config.site_stylesheet for config in configs if config.module_name in enabled]}
