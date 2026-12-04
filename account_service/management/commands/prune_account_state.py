from django.core.management.base import BaseCommand
from django.core.management import call_command
from django.utils import timezone
from datetime import timedelta
from account_service.models import Invitation, StatusInvitation, AccountDeviceStatus, ControllerGrant, PresenceProbe, WorkspaceListing

class Command(BaseCommand):
    help = "Remove expired invitations and sessions and old login attempt records."
    def handle(self, *args, **kwargs):
        from axes.models import AccessAttempt
        Invitation.objects.filter(expires_at__lt=timezone.now()).delete()
        AccessAttempt.objects.filter(attempt_time__lt=timezone.now()-timedelta(days=1)).delete()
        StatusInvitation.objects.filter(expires_at__lt=timezone.now()).delete()
        AccountDeviceStatus.objects.filter(revoked_at__lt=timezone.now()-timedelta(days=30)).delete()
        WorkspaceListing.objects.filter(expires_at__lt=timezone.now()-timedelta(minutes=1)).delete()
        PresenceProbe.objects.filter(expires_at__lt=timezone.now()-timedelta(days=1)).delete()
        ControllerGrant.objects.filter(expires_at__lt=timezone.now()-timedelta(days=1)).delete()
        call_command("clearsessions")
