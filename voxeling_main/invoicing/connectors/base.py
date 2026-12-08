from ...models import PlatformConnection

class Connector:
    # Contrat d'une plateforme agréée : une sous-classe par plateforme (voir docs/facturation.md)
    name = ""
    label = ""

    def __init__(self):
        self.connection = PlatformConnection.objects.filter(connector=self.name).first()

    @property
    def connected(self):
        return self.connection is not None

    def is_configured(self):
        # Identifiants de l'application Voxeling présents dans la configuration du serveur
        raise NotImplementedError

    def authorize_url(self, state, redirect_uri):
        raise NotImplementedError

    def connect(self, code, redirect_uri, user):
        # Échange le code d'autorisation contre des jetons et enregistre la connexion
        raise NotImplementedError

    def disconnect(self):
        if self.connection:
            self.connection.delete()
            self.connection = None

    def issue(self, invoice, invoicing_settings):
        # Crée la facture (ou l'avoir) sur la plateforme, puis la transmet si le destinataire est joignable
        raise NotImplementedError

    def refresh(self, invoice):
        # Met à jour statut, numéro, document et cycle de vie
        raise NotImplementedError

    def mark_paid(self, invoice, paid_at):
        raise NotImplementedError

    def cancel(self, invoice):
        raise NotImplementedError

    def received_invoices(self):
        # Factures reçues des fournisseurs : liste de dictionnaires (voir ReceivedInvoice)
        raise NotImplementedError

    def document_url(self, attachment_id):
        # Adresse temporaire du document (PDF Factur-X)
        raise NotImplementedError
