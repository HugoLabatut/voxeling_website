"""
URL configuration for voxeling_website project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.0/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.conf import settings
from django.conf.urls.i18n import i18n_patterns
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import path, include
from voxeling_main.urls import site_urlpatterns
from voxeling_main.modules.urls import module_api_urlpatterns, module_site_urlpatterns

urlpatterns = [
    # Avant le site : les pages du CMS captent toutes les autres adresses
    path('admin/', admin.site.urls),
    *module_api_urlpatterns(),
    path('', include("voxeling_main.urls")),
]

# Le site dans chaque langue : sans préfixe en français, /en/ pour l'anglais.
# Les pages publiques des modules passent avant celles du CMS.
urlpatterns += i18n_patterns(*module_site_urlpatterns(), *site_urlpatterns, prefix_default_language=False)

# Images de la médiathèque en développement (servies par nginx en production)
urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
