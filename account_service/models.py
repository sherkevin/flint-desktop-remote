import uuid
from django.conf import settings
from django.db import models

class Invitation(models.Model):
    digest = models.CharField(max_length=64, unique=True)
    expires_at = models.DateTimeField()
    used_at = models.DateTimeField(null=True, blank=True)

class InventoryDevice(models.Model):
    PLATFORMS = [(x, x) for x in ("Windows", "Linux", "macOS", "Other")]
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    label = models.CharField(max_length=80)
    platform = models.CharField(max_length=20, choices=PLATFORMS)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
