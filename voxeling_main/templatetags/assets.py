"""
-> Gestionara - assets.py
-> Template tags for static assets
-> Copyright (c) Voxeling. All rights reserved.
"""

import os

from django import template
from django.contrib.staticfiles import finders
from django.templatetags.static import static

register = template.Library()

@register.simple_tag
def versioned_static(path):
    # Appends the file's modification time to its URL so browsers reload it after an update
    url = static(path)
    location = finders.find(path)
    if not location:
        return url
    return f"{url}?v={int(os.path.getmtime(location))}"
