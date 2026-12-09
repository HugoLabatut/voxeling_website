"""
-> Gestionara - urls.py
-> Invoicing API URLs
-> Copyright (c) Voxeling. All rights reserved.
"""

from django.urls import path

from . import views

urlpatterns = [
    path("api/gestionara/invoicing/settings/", views.invoicing_settings, name="gestionara-invoicing-settings"),
    path("api/gestionara/invoicing/connectors/<str:name>/", views.connector_detail, name="gestionara-invoicing-connector"),
    # Callback URL registered with each platform (Voxeling's OAuth app)
    path("api/gestionara/invoicing/<str:name>/callback/", views.connector_callback, name="gestionara-invoicing-callback"),
    path("api/gestionara/invoicing/customers/", views.customers, name="gestionara-invoicing-customers"),
    path("api/gestionara/invoicing/customers/<int:customer_id>/", views.customer_detail, name="gestionara-invoicing-customer"),
    path("api/gestionara/invoicing/invoices/", views.invoices, name="gestionara-invoicing-invoices"),
    path("api/gestionara/invoicing/invoices/<int:invoice_id>/", views.invoice_detail, name="gestionara-invoicing-invoice"),
    path("api/gestionara/invoicing/invoices/<int:invoice_id>/document/", views.invoice_document, name="gestionara-invoicing-invoice-document"),
    path("api/gestionara/invoicing/invoices/<int:invoice_id>/<str:action>/", views.invoice_action, name="gestionara-invoicing-invoice-action"),
    path("api/gestionara/invoicing/received/", views.received_invoices, name="gestionara-invoicing-received"),
    path("api/gestionara/invoicing/received/<int:received_id>/document/", views.received_document, name="gestionara-invoicing-received-document"),
    path("api/gestionara/invoicing/summary/", views.summary, name="gestionara-invoicing-summary"),
]
