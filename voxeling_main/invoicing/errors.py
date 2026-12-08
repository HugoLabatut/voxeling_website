class InvoicingError(Exception):
    # Message affiché tel quel dans Gestionara : en français, sans jargon
    pass

class PlatformError(InvoicingError):
    # Erreur renvoyée par une plateforme agréée
    def __init__(self, message, status=None):
        super().__init__(message)
        self.status = status
