from django.utils import translation
from .models import MenuItem, SiteStyle
from .languages import language_links

def site_menus(request):
    # Chaque langue a ses menus
    items = MenuItem.objects.select_related("page").filter(language=translation.get_language())
    return {
        "header_menu": [item for item in items if item.location == MenuItem.Location.HEADER and is_visible(item)],
        "footer_menu": [item for item in items if item.location == MenuItem.Location.FOOTER and is_visible(item)]
    }

def is_visible(item):
    # Un lien vers une page non publiée ne s'affiche pas
    return item.page is None or item.page.is_live()

def site_style(request):
    return {"site_style": SiteStyle.load()}

def site_languages(request):
    return {
        "current_language": translation.get_language(),
        "language_links": language_links(request)
    }
