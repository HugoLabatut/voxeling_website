import os

from django import template
from django.contrib.staticfiles import finders
from django.templatetags.static import static

register = template.Library()

@register.simple_tag
def versioned_static(path):
    # Ajoute la date de modification du fichier à son adresse : après une mise à jour,
    # les navigateurs rechargent la feuille de style au lieu de garder l'ancienne en cache
    url = static(path)
    location = finders.find(path)
    if not location:
        return url
    return f"{url}?v={int(os.path.getmtime(location))}"
