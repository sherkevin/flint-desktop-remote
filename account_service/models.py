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

class AccountDeviceStatus(models.Model):
    """An owner-authorized status-only device registration, never an execution grant."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    label = models.CharField(max_length=80)
    platform = models.CharField(max_length=20, choices=InventoryDevice.PLATFORMS)
    created_at = models.DateTimeField(auto_now_add=True)
    last_seen_at = models.DateTimeField(null=True, blank=True)
    disconnected_at = models.DateTimeField(null=True, blank=True)
    revoked_at = models.DateTimeField(null=True, blank=True)
    allow_probe = models.BooleanField(default=False)
    allow_workspace_listing = models.BooleanField(default=False)
    status_key_digest = models.CharField(max_length=64, unique=True, null=True)
    key_expires_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]

    @property
    def connection_state(self):
        from django.utils import timezone
        from datetime import timedelta
        now = timezone.now()
        if self.revoked_at:
            return "revoked"
        if not self.last_seen_at:
            return "pending"
        if self.disconnected_at or not self.key_expires_at or self.key_expires_at <= now:
            return "offline"
        return "online" if self.last_seen_at >= now - timedelta(seconds=90) else "offline"

class StatusInvitation(models.Model):
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    digest = models.CharField(max_length=64, unique=True)
    expires_at = models.DateTimeField()
    used_at = models.DateTimeField(null=True, blank=True)

class ControllerGrant(models.Model):
    """Short-lived grant to read account-owned device presence only."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    allow_probe = models.BooleanField(default=False)
    allow_workspace_listing = models.BooleanField(default=False)
    key_digest = models.CharField(max_length=64, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    revoked_at = models.DateTimeField(null=True, blank=True)

class PresenceProbe(models.Model):
    """Fixed, empty presence challenge. No task type, arguments or command payload."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    device = models.ForeignKey(AccountDeviceStatus, on_delete=models.CASCADE)
    grant = models.ForeignKey(ControllerGrant, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    responded_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        indexes = [models.Index(fields=["device", "expires_at"])]

class WorkspaceListing(models.Model):
    """One fixed, non-recursive directory listing of a locally consented workspace."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    device = models.ForeignKey(AccountDeviceStatus, on_delete=models.CASCADE)
    grant = models.ForeignKey(ControllerGrant, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    responded_at = models.DateTimeField(null=True, blank=True)
    result = models.JSONField(null=True, blank=True)

    class Meta:
        indexes = [models.Index(fields=["device", "expires_at"])]
