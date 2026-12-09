"""
-> Gestionara - base.py
-> Contract of an approved invoicing platform
-> Copyright (c) Voxeling. All rights reserved.
"""

from ...models import PlatformConnection

class Connector:
    # One subclass per platform (see docs/facturation.md)
    name = ""
    label = ""

    def __init__(self):
        self.connection = PlatformConnection.objects.filter(connector=self.name).first()

    @property
    def connected(self):
        return self.connection is not None

    def is_configured(self):
        raise NotImplementedError

    def authorize_url(self, state, redirect_uri):
        raise NotImplementedError

    def connect(self, code, redirect_uri, user):
        # Exchanges the authorization code for tokens and saves the connection
        raise NotImplementedError

    def disconnect(self):
        if self.connection:
            self.connection.delete()
            self.connection = None

    def issue(self, invoice, invoicing_settings):
        # Creates the invoice or credit note, then sends it if the recipient is reachable
        raise NotImplementedError

    def refresh(self, invoice):
        raise NotImplementedError

    def mark_paid(self, invoice, paid_at):
        raise NotImplementedError

    def cancel(self, invoice):
        raise NotImplementedError

    def received_invoices(self):
        # List of dicts (see ReceivedInvoice)
        raise NotImplementedError

    def document_url(self, attachment_id):
        # Temporary URL of the Factur-X PDF
        raise NotImplementedError
