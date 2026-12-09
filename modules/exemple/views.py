"""
-> Gestionara - views.py
-> Example module: API and public views
-> Copyright (c) Voxeling. All rights reserved.
"""

from django.shortcuts import get_object_or_404, render
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response

from voxeling_main.modules import module_permission
from .models import Annonce
from .serializers import AnnonceSerializer

@api_view(["GET"])
@permission_classes([module_permission("exemple")])
def resume(request):
    # Dashboard card: readable by any Gestionara user
    return Response({"en_cours": Annonce.en_cours().count(), "total": Annonce.objects.count()})

@api_view(["GET", "POST"])
@permission_classes([module_permission("exemple", "gerer_annonces")])
def annonces(request):
    if request.method == "POST":
        serializer = AnnonceSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)
    return Response(AnnonceSerializer(Annonce.objects.all(), many=True).data)

@api_view(["PATCH", "DELETE"])
@permission_classes([module_permission("exemple", "gerer_annonces")])
def annonce_detail(request, annonce_id):
    annonce = get_object_or_404(Annonce, pk=annonce_id)
    if request.method == "DELETE":
        annonce.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
    serializer = AnnonceSerializer(annonce, data=request.data, partial=True)
    serializer.is_valid(raise_exception=True)
    serializer.save()
    return Response(serializer.data)

def liste_publique(request):
    return render(request, "exemple/annonces.html", {"annonces": Annonce.en_cours()})
