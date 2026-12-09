"""
-> Gestionara - __init__.py
-> Approved platforms known to Gestionara
-> Copyright (c) Voxeling. All rights reserved.
"""

from ..errors import InvoicingError
from .qonto import QontoConnector

CONNECTORS = {connector.name: connector for connector in (QontoConnector,)}

def get_connector(name):
    if name not in CONNECTORS:
        raise InvoicingError("Plateforme de facturation inconnue.")
    return CONNECTORS[name]()
