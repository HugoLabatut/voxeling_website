"""
-> Gestionara - urls.py
-> Site, back office and API URLs
-> Copyright (c) Voxeling. All rights reserved.
"""

from django.urls import path
from . import views
from django.contrib.auth import views as auth_views
from .invoicing.urls import urlpatterns as invoicing_urlpatterns

# One URL per language (/contact/, /en/contact/), see voxeling_website/urls.py
site_urlpatterns = [
    path('', views.index, name="index"),
    path('contact/', views.contact, name="contact"),
    path('success/', views.success, name="success"),
    path('legal/', views.legal, name="legal"),
    path('privacy/', views.privacy, name="privacy"),
    path('cgv/', views.cgv, name="cgv"),
    path('plan/', views.plan, name="plan"),

    # CMS pages: always last, after the fixed URLs
    path('<slug:slug>/', views.cms_page, name="cms-page"),
]

urlpatterns = [
    path("api/gestionara/me/", views.current_user, name="gestionara-current-user"),
    path("api/gestionara/me/password/", views.change_password, name="gestionara-change-password"),
    path("api/gestionara/users/", views.users, name="gestionara-users"),
    path("api/gestionara/users/<int:user_id>/", views.update_user, name="gestionara-update-user"),

    path("api/gestionara/pages/", views.pages, name="gestionara-pages"),
    path("api/gestionara/pages/<int:page_id>/", views.page_detail, name="gestionara-page-detail"),
    path("api/gestionara/pages/<int:page_id>/status/", views.page_status, name="gestionara-page-status"),
    path("api/gestionara/pages/<int:page_id>/translate/", views.page_translate, name="gestionara-page-translate"),
    path("api/gestionara/media/", views.media, name="gestionara-media"),
    path("api/gestionara/media/<int:media_id>/", views.media_detail, name="gestionara-media-detail"),
    path("api/gestionara/documents/", views.documents, name="gestionara-documents"),
    path("api/gestionara/documents/<int:document_id>/", views.document_detail, name="gestionara-document-detail"),
    path("api/gestionara/menus/", views.menus, name="gestionara-menus"),
    path("api/gestionara/menus/<int:item_id>/", views.menu_detail, name="gestionara-menu-detail"),
    path("api/gestionara/settings/", views.site_settings, name="gestionara-settings"),
    path("api/gestionara/style/", views.site_style, name="gestionara-style"),
    path("api/gestionara/identity/", views.site_identity, name="gestionara-identity"),
    path("api/gestionara/stats/", views.stats, name="gestionara-stats"),
    path("api/gestionara/installed-modules/", views.installed_modules, name="gestionara-modules"),
    path("api/gestionara/installed-modules/<str:name>/", views.installed_module_detail, name="gestionara-module-detail"),
    *invoicing_urlpatterns,

    path(
        "gestionara/set-password/<uidb64>/<token>/",
        auth_views.PasswordResetConfirmView.as_view(
            template_name="gestionara/set_password.html",
            success_url="/gestionara/login/",
        ),
        name="gestionara-set-password"
    ),

    path('gestionara/', views.gestionara, name="gestionara"),

    path('gestionara/login/',
             views.GestionaraLoginView.as_view(),
             name="gestionara-login"
    ),

    path('gestionara/logout/',
         auth_views.LogoutView.as_view(),
         name="gestionara-logout"
    ),
    path('gestionara/preview/<int:page_id>/', views.gestionara_preview, name="gestionara-preview"),
    path('gestionara/<path:route>', views.gestionara),
]

