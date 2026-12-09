"""
-> Gestionara - languages.py
-> Site languages and language switch links
-> Copyright (c) Voxeling. All rights reserved.
"""

from django.conf import settings
from django.http import Http404
from django.urls import reverse, translate_url
from django.utils import translation

from .models import SiteSettings

LANGUAGE_NAMES = dict(settings.LANGUAGES)

class LanguageMiddleware:
    # A closed language has no URL on the site
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        language = translation.get_language_from_path(request.path_info)
        if (
            language
            and language != settings.LANGUAGE_CODE
            and language not in SiteSettings.load().enabled_languages()
        ):
            raise Http404
        return self.get_response(request)

def language_links(request):
    # A CMS page lists its translations; a fixed page exists in every language
    translations = getattr(request, "page_translations", None)
    links = []

    for code in SiteSettings.load().enabled_languages():
        if translations is None:
            url, exact = translate_url(request.path_info, code), True
        elif code in translations:
            url, exact = translations[code], True
        else:
            with translation.override(code):
                url, exact = reverse("index"), False

        links.append({
            "code": code,
            "name": LANGUAGE_NAMES[code],
            "url": url,
            "absolute_url": request.build_absolute_uri(url),
            "exact": exact,
            "active": code == translation.get_language(),
        })

    return links if len(links) > 1 else []
