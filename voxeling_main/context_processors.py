from .models import MenuItem

def site_menus(request):
    items = MenuItem.objects.select_related("page")
    return {
        "header_menu": [item for item in items if item.location == MenuItem.Location.HEADER and is_visible(item)],
        "footer_menu": [item for item in items if item.location == MenuItem.Location.FOOTER and is_visible(item)]
    }

def is_visible(item):
    # Un lien vers une page non publiée ne s'affiche pas
    return item.page is None or item.page.is_live()
