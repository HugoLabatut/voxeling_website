"""
-> Gestionara - crypto.py
-> Encryption of platform credentials
-> Copyright (c) Voxeling. All rights reserved.
"""

from cryptography.fernet import Fernet, InvalidToken
from django.conf import settings

from .errors import InvoicingError

# Authenticated encryption (Fernet: AES-128-CBC + HMAC-SHA256)

def generate_key():
    return Fernet.generate_key().decode()

def encryption_ready():
    try:
        fernet()
    except InvoicingError:
        return False
    return True

def fernet():
    if not settings.GESTIONARA_ENCRYPTION_KEY:
        raise InvoicingError("La clé de chiffrement GESTIONARA_ENCRYPTION_KEY n'est pas configurée sur le serveur.")
    try:
        return Fernet(settings.GESTIONARA_ENCRYPTION_KEY)
    except ValueError:
        raise InvoicingError("La clé GESTIONARA_ENCRYPTION_KEY est invalide : générez-la avec « python manage.py invoicing generate-key ».")

def encrypt(text):
    return fernet().encrypt(text.encode()).decode() if text else ""

def decrypt(token):
    if not token:
        return ""
    try:
        return fernet().decrypt(token.encode()).decode()
    except InvalidToken:
        raise InvoicingError("Les accès à la plateforme ne peuvent plus être lus (clé de chiffrement changée ?) : reconnectez la plateforme.")
