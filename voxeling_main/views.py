import base64

from django.shortcuts import render, redirect
from .forms import ClientContactForm
from django.conf import settings
from django.core.mail import EmailMessage
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import BasePermission
from rest_framework.response import Response
from django.contrib.auth import get_user_model
from django.shortcuts import get_object_or_404
from rest_framework.permissions import IsAdminUser
from .serializers import UserUpdateSerializer
from .serializers import ManagedUserSerializer, UserCreateSerializer
from django.contrib.auth.tokens import default_token_generator
from django.core.mail import send_mail
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode
from django.urls import reverse
from rest_framework import status

class GestionaraPermission(BasePermission):
    def has_permission(self, request, view):
        user = request.user
        return user.is_authenticated and (
            user.is_staff or user.groups.filter(name="Employee").exists()
        )

# API

@api_view(["GET"])
@permission_classes([GestionaraPermission])
def current_user(request):
    name = request.user.get_full_name().strip() or request.user.get_username()
    return Response({
        "name": request.user.get_username(),
        "is_staff": request.user.is_staff
    })

@api_view(["GET", "POST"])
@permission_classes([IsAdminUser])
def users(request):
    if request.method == "POST":
        serializer = UserCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()

        uid = urlsafe_base64_encode(force_bytes(user.pk))
        token = default_token_generator.make_token(user)
        link = request.build_absolute_uri(
            reverse(
                "gestionara-set-password",
                kwargs={"uidb64": uid, "token": token},
            )
        )

        send_mail(
            "Définir votre mot de passe Gestionara",
            f"Bonjour {user.username}, définissez votre mot de passe avec le lien suivant : {link}",
            settings.DEFAULT_FROM_EMAIL,
            [user.email],
            fail_silently=False,
        )

        return Response(
            ManagedUserSerializer(user).data,
            status=status.HTTP_201_CREATED,
        )

    if not request.user.is_staff:
        return Response(
            {"detail": "Réservé aux administrateurs"},
            status=403
        )

    queryset = (
        get_user_model()
        .objects
        .prefetch_related("groups")
        .order_by("id")
    )

    serializer = ManagedUserSerializer(queryset, many=True)
    return Response(serializer.data)

@api_view(["PATCH", "DELETE"])
@permission_classes([IsAdminUser])
def update_user(request, user_id):
    user = get_object_or_404(get_user_model(), pk=user_id)

    if request.method == "DELETE":
        if user.pk == request.user.pk:
            return Response(
                {"detail": "Vous ne pouvez pas supprimer votre propre compte utilisateur."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if user.is_superuser and not request.user.is_superuser:
            return Response(
                {"detail": "Seul un superuser peut supprimer ce compte."},
                status=status.HTTP_403_FORBIDDEN
            )

        user.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    serializer = UserUpdateSerializer(user, data=request.data, partial=True)
    serializer.is_valid(raise_exception=True)
    serializer.save()
    return Response(serializer.data)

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

# Back-office access
@login_required(login_url="gestionara-login")
def gestionara(request, route=None):
    if not (
        request.user.is_staff
        or request.user.groups.filter(name="Employee").exists()
    ):
        raise PermissionDenied
    return render(request, "gestionara/index.html")


