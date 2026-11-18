from django.shortcuts import render, redirect
from .forms import ClientContactForm
from django.conf import settings
from django.core.mail import EmailMessage

# Create your views here.

def index(request):
    return render(request, "voxeling_main/index.html")

def contact(request):
    if request.method == "POST":
        form = ClientContactForm(request.POST)
        if form.is_valid():
            name = form.cleaned_data["name"]
            firstname = form.cleaned_data["firstname"]
            email = form.cleaned_data["email"]
            telephone = form.cleaned_data["telephone"]
            company = form.cleaned_data["company"]
            message = form.cleaned_data["message"]

            data = form.cleaned_data
            mail = EmailMessage(
                subject=f"Nouveau message de contact = {data['name']} {data['firstname']}",
                body=(
                    f"Nom: {data['name']} {data['firstname']}\n"
                    f"E-mail : {data['email']}\n"
                    f"Téléphone : {data['telephone'] or 'Non renseigné'}\n"
                    f"Entreprise : {data['company'] or 'Non renseigné'}\n"
                    f"Message : \n{data['message']}"
                ),
                to=[settings.CONTACT_EMAIL],
                reply_to=[data["email"]]
            )
            mail.send(fail_silently=False)

            return redirect("success")
    else:
        form = ClientContactForm()

    return render(request, "voxeling_main/contact.html", {"form": form})

def success(request):
    return render(request, "voxeling_main/success.html")

def legal(request):
    return render(request, "voxeling_main/legal.html")

def privacy(request):
    return render(request, "voxeling_main/privacy.html")

def plan(request):
    return render(request, "voxeling_main/plan.html")

