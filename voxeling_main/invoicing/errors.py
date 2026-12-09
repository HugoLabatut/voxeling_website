"""
-> Gestionara - errors.py
-> Invoicing errors
-> Copyright (c) Voxeling. All rights reserved.
"""

class InvoicingError(Exception):
    # Shown as is in Gestionara: in French, without jargon
    pass

class PlatformError(InvoicingError):
    def __init__(self, message, status=None):
        super().__init__(message)
        self.status = status
