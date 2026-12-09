"""
-> Gestionara - models.py
-> Example module: announcement model
-> Copyright (c) Voxeling. All rights reserved.
"""

from django.db import models
from django.utils import timezone


class Annonce(models.Model):
    texte = models.CharField(max_length=200)
    lien = models.CharField(max_length=500, blank=True)
    # Without an end date, the announcement stays until removed
    fin = models.DateField(null=True, blank=True)
    active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.texte

    @classmethod
    def en_cours(cls):
        today = timezone.localdate()
        return cls.objects.filter(active=True).filter(models.Q(fin__isnull=True) | models.Q(fin__gte=today))
