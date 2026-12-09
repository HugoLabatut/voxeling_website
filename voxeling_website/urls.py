"""
-> Gestionara - urls.py
-> Root URLs, per language
-> Copyright (c) Voxeling. All rights reserved.
"""

from django.conf import settings
from django.conf.urls.i18n import i18n_patterns
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import path, include
from voxeling_main.urls import site_urlpatterns
from voxeling_main.modules.urls import module_api_urlpatterns, module_site_urlpatterns

urlpatterns = [
    # Before the site: CMS pages catch every other URL
    path('admin/', admin.site.urls),
    *module_api_urlpatterns(),
    path('', include("voxeling_main.urls")),
]

# Unprefixed in French, /en/ for English. Module public pages come before CMS pages.
urlpatterns += i18n_patterns(*module_site_urlpatterns(), *site_urlpatterns, prefix_default_language=False)

# Media in development (served by nginx in production)
urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
