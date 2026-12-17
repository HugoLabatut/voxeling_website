"""
-> Gestionara - serializers.py
-> Example module: API serializers
-> Copyright (c) Voxeling. All rights reserved.
"""

from rest_framework import serializers

from gestionara_sdk.security import is_safe_url
from .models import Annonce


class AnnonceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Annonce
        fields = ("id", "texte", "lien", "fin", "active", "created_at")
        read_only_fields = ("created_at",)

    def validate_lien(self, lien):
        lien = lien.strip()
        if lien and not is_safe_url(lien):
            raise serializers.ValidationError("Le lien doit commencer par /, http:// ou https://.")
        return lien
