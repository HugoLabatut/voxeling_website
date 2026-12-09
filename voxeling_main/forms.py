"""
-> Gestionara - forms.py
-> Public site forms
-> Copyright (c) Voxeling. All rights reserved.
"""

import time

from django import forms
from django.core import signing
from django.utils.translation import gettext_lazy as _

# Anti-robot checks: a hidden field that people leave empty, and a signed
# display time (a person takes more than a few seconds to write a message)
CONTACT_TOKEN_SALT = "gestionara.contact"
CONTACT_MIN_SECONDS = 3
CONTACT_MAX_AGE = 24 * 60 * 60
SINGLE_LINE_FIELDS = ("name", "firstname", "telephone", "company")

def contact_token(now=None):
    return signing.dumps(int(now if now is not None else time.time()), salt=CONTACT_TOKEN_SALT)

class ClientContactForm(forms.Form):
    name = forms.CharField(
        required=True, 
        label=_("Nom *"), 
        widget=forms.TextInput(attrs={"class": "form-control"})
    )
    firstname = forms.CharField(
        required=True, 
        label=_("Prénom *"), 
        widget=forms.TextInput(attrs={"class": "form-control"})
    )
    email = forms.EmailField(
        required=True, 
        label=_("Adresse E-Mail *"), 
        widget=forms.TextInput(attrs={"class": "form-control"})
    )
    telephone = forms.CharField(
        max_length=10, 
        required=False,
        label=_("Numéro de téléphone"), 
        widget=forms.TextInput(attrs={"class": "form-control"})
    )
    company = forms.CharField(
        required=False,
        label=_("Entreprise ou organisation"), 
        widget=forms.TextInput(attrs={"class": "form-control"})
    )
    message = forms.CharField(
        max_length=1000, 
        required=True,
        label=_("Votre message (1000 caractères maximum) *"),
        widget=forms.Textarea(attrs={"class": "form-control"})
    )
    # Honeypot, hidden by CSS: only robots fill it in
    website = forms.CharField(
        required=False,
        label=_("Ne pas remplir ce champ"),
        widget=forms.TextInput(attrs={"autocomplete": "off", "tabindex": "-1"})
    )
    started = forms.CharField(required=False, widget=forms.HiddenInput)

    def fresh_token(self):
        return contact_token()

    def is_spam(self):
        return bool(self.cleaned_data.get("website"))

    def clean_started(self):
        token = self.cleaned_data.get("started", "")
        try:
            started = signing.loads(token, salt=CONTACT_TOKEN_SALT, max_age=CONTACT_MAX_AGE)
        except signing.BadSignature:
            raise forms.ValidationError(_("Le formulaire a expiré : envoyez-le à nouveau."))
        if time.time() - started < CONTACT_MIN_SECONDS:
            raise forms.ValidationError(_("Envoi trop rapide : vérifiez votre message puis envoyez-le à nouveau."))
        return token

    def clean(self):
        data = super().clean()
        # These go into the e-mail subject and headers: one line each
        for field in SINGLE_LINE_FIELDS:
            if isinstance(data.get(field), str):
                data[field] = " ".join(data[field].split())
        return data
