from django import forms
from django.utils.translation import gettext_lazy as _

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

