from ..errors import InvoicingError
from .qonto import QontoConnector

# Plateformes agréées connues de Gestionara
CONNECTORS = {connector.name: connector for connector in (QontoConnector,)}

def get_connector(name):
    if name not in CONNECTORS:
        raise InvoicingError("Plateforme de facturation inconnue.")
    return CONNECTORS[name]()
