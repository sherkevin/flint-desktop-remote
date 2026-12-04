import hashlib
import secrets
from datetime import timedelta
from django.core.management.base import BaseCommand
from django.utils import timezone
from account_service.models import Invitation

class Command(BaseCommand):
    help = "Create one private single-use account invitation valid for 24 hours. Deliver only through a private channel."
    def handle(self, *args, **kwargs):
        code = secrets.token_urlsafe(32)
        Invitation.objects.create(digest=hashlib.sha256(code.encode()).hexdigest(), expires_at=timezone.now()+timedelta(hours=24))
        self.stdout.write(code)
