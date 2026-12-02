from django.urls import path
from . import views
from django.contrib.auth import views as auth_views

urlpatterns = [
    path('', views.index, name="index"),
    path('contact/', views.contact, name="contact"),
    path('success/', views.success, name="success"),
    path('legal/', views.legal, name="legal"),
    path('privacy/', views.privacy, name="privacy"),
    path('plan/', views.plan, name="plan"),

    path("api/gestionara/me/", views.current_user, name="gestionara-current-user"),
    path("api/gestionara/users/", views.users, name="gestionara-users"),
    path("api/gestionara/users/<int:user_id>/", views.update_user, name="gestionara-update-user"),

    path(
        "gestionara/set-password/<uidb64>/<token>/",
        auth_views.PasswordResetConfirmView.as_view(
            template_name="registration/password_reset_confirm.html",
            success_url="/gestionara/login/",
        ),
        name="gestionara-set-password"
    ),

    path('gestionara/', views.gestionara, name="gestionara"),

    path('gestionara/login/',
             auth_views.LoginView.as_view(template_name="registration/login.html"),
             name="gestionara-login"
    ),

    path('gestionara/logout/',
         auth_views.LogoutView.as_view(),
         name="gestionara-logout"
    ),
    path('gestionara/<path:route>', views.gestionara),
]

