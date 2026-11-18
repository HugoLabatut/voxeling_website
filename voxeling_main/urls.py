from django.urls import path
from . import views

urlpatterns = [
    path('', views.index, name="index"),
    path('contact/', views.contact, name="contact"),
    path('success/', views.success, name="success"),
    path('legal/', views.legal, name="legal"),
    path('privacy/', views.privacy, name="privacy"),
    path('plan/', views.plan, name="plan")
]

