from django import forms

class ClientContactForm(forms.Form):
    name = forms.CharField(
        required=True, 
        label="Nom *", 
        widget=forms.TextInput(attrs={"class": "form-control"})
    )
    firstname = forms.CharField(
        required=True, 
        label="Prénom *", 
        widget=forms.TextInput(attrs={"class": "form-control"})
    )
    email = forms.EmailField(
        required=True, 
        label="Adresse E-Mail *", 
        widget=forms.TextInput(attrs={"class": "form-control"})
    )
    telephone = forms.CharField(
        max_length=10, 
        required=False,
        label="Numéro de téléphone", 
        widget=forms.TextInput(attrs={"class": "form-control"})
    )
    company = forms.CharField(
        required=False,
        label="Entreprise ou organisation", 
        widget=forms.TextInput(attrs={"class": "form-control"})
    )
    message = forms.CharField(
        max_length=1000, 
        required=True,
        label="Votre message (1000 caractères maximum) *",
        widget=forms.Textarea(attrs={"class": "form-control"})
    )

