"""
-> Gestionara - middleware.py
-> Blocks the URLs of disabled modules
-> Copyright (c) Voxeling. All rights reserved.
"""

from django.http import Http404
from django.utils import translation

from .registry import enabled_module_names, module_configs

class ModuleMiddleware:
    # A disabled module has no URLs: neither its API nor its public pages
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        name = self.module_of(request.path_info)
        if name and name not in enabled_module_names():
            raise Http404
        return self.get_response(request)

    @staticmethod
    def module_of(path):
        names = {config.module_name for config in module_configs()}
        if not names:
            return None
        if path.startswith("/api/gestionara/modules/"):
            name = path.removeprefix("/api/gestionara/modules/").split("/", 1)[0]
            return name if name in names else None

        # Public pages: /<name>/... or /en/<name>/...
        parts = [part for part in path.split("/") if part]
        language = translation.get_language_from_path(path)
        if language and parts and parts[0] == language:
            parts = parts[1:]
        return parts[0] if parts and parts[0] in names else None
