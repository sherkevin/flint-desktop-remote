import hashlib
import secrets
from datetime import timedelta
from django.contrib.auth.models import User
from django.test import TestCase, Client
from django.urls import reverse
from django.utils import timezone
from .models import StatusInvitation, AccountDeviceStatus

def issue(user, expired=False):
    code=secrets.token_urlsafe(32)
    StatusInvitation.objects.create(owner=user,digest=hashlib.sha256(code.encode()).hexdigest(),expires_at=timezone.now()+timedelta(minutes=-1 if expired else 5))
    return code

class StatusAcceptance(TestCase):
    def setUp(self):
        self.a=User.objects.create_user("status-alice")
        self.b=User.objects.create_user("status-bob")
        self.device=Client(enforce_csrf_checks=True)
        self.portal=Client(enforce_csrf_checks=True)

    def register(self,code,**extra):
        values={"code":code,"label":"Synthetic test machine","platform":"Linux","consent":True,**extra}
        return self.device.post(reverse("status-register"),values,content_type="application/json")

    def heartbeat(self,key,data=None):
        return self.device.post(reverse("status-heartbeat"),{} if data is None else data,content_type="application/json",HTTP_AUTHORIZATION="Bearer "+key)

    def sign_in(self,user):
        self.portal.force_login(user,backend="django.contrib.auth.backends.ModelBackend")
        self.portal.get(reverse("inventory"))
        return self.portal.cookies["flint_remote_account_csrf"].value

    def test_explicit_consent_and_single_use_registration(self):
        code=issue(self.a)
        self.assertEqual(self.register(code,consent=False).status_code,400)
        self.assertEqual(self.register(code,platform="unknown").status_code,400)
        self.assertEqual(self.register(issue(self.a,True)).status_code,403)
        response=self.register(code)
        self.assertEqual(response.status_code,201)
        data=response.json()
        self.assertEqual(data["scope"],"status-only")
        rec=AccountDeviceStatus.objects.get(pk=data["device_id"])
        self.assertEqual(rec.owner,self.a)
        self.assertNotEqual(rec.status_key_digest,data["status_key"])
        self.assertEqual(rec.connection_state,"online")
        self.assertEqual(self.register(code).status_code,403)
        self.assertEqual(AccountDeviceStatus.objects.count(),1)

    def test_owner_only_issue_list_and_revoke(self):
        code=issue(self.a)
        r=self.register(code).json()
        rec=AccountDeviceStatus.objects.get(pk=r["device_id"])
        csrf=self.sign_in(self.b)
        page=self.portal.get(reverse("inventory"))
        self.assertNotContains(page,rec.label)
        self.assertEqual(self.portal.post(reverse("status-revoke",args=[rec.id]),{"csrfmiddlewaretoken":csrf}).status_code,404)
        self.portal.logout()
        csrf=self.sign_in(self.a)
        self.assertContains(self.portal.get(reverse("inventory")),rec.label)
        self.assertEqual(self.portal.post(reverse("status-revoke",args=[rec.id])).status_code,403)
        self.assertEqual(self.portal.post(reverse("status-revoke",args=[rec.id]),{"csrfmiddlewaretoken":csrf}).status_code,302)
        self.assertEqual(self.heartbeat(r["status_key"]).status_code,401)

    def test_authenticated_heartbeat_returns_no_commands(self):
        r=self.register(issue(self.a)).json()
        key=r["status_key"]
        self.assertEqual(self.heartbeat("x"*43).status_code,401)
        self.assertEqual(self.heartbeat(key,{"unexpected":"data"}).status_code,400)
        response=self.heartbeat(key)
        self.assertEqual(response.status_code,200)
        self.assertEqual(response.json(),{"status":"ok","scope":"status-only"})
        self.assertEqual(self.device.get(reverse("inventory"),HTTP_AUTHORIZATION="Bearer "+key).status_code,302)

    def test_status_becomes_offline_and_expired_key_is_rejected(self):
        r=self.register(issue(self.a)).json()
        rec=AccountDeviceStatus.objects.get(pk=r["device_id"])
        rec.last_seen_at=timezone.now()-timedelta(seconds=91)
        rec.save(update_fields=["last_seen_at"])
        self.assertEqual(rec.connection_state,"offline")
        self.assertEqual(self.heartbeat(r["status_key"]).status_code,200)
        rec.refresh_from_db()
        self.assertEqual(rec.connection_state,"online")
        rec.key_expires_at=timezone.now()-timedelta(seconds=1)
        rec.save(update_fields=["key_expires_at"])
        self.assertEqual(self.heartbeat(r["status_key"]).status_code,401)

    def test_disconnect_invalidates_status_key(self):
        r=self.register(issue(self.a)).json()
        response=self.device.post(reverse("status-disconnect"),{},content_type="application/json",HTTP_AUTHORIZATION="Bearer "+r["status_key"])
        self.assertEqual(response.status_code,200)
        rec=AccountDeviceStatus.objects.get(pk=r["device_id"])
        self.assertEqual(rec.connection_state,"offline")
        self.assertIsNone(rec.status_key_digest)
        self.assertEqual(self.heartbeat(r["status_key"]).status_code,401)

    def test_browser_credentials_are_not_accepted_by_device_endpoint(self):
        code=issue(self.a)
        payload={"code":code,"label":"Test","platform":"Linux","consent":True}
        self.assertEqual(self.device.post(reverse("status-register"),payload,content_type="application/json",HTTP_ORIGIN="https://testserver").status_code,403)
        self.assertEqual(self.register(code).status_code,201)

    def test_status_invitation_requires_login_csrf_and_replaces_old_code(self):
        self.assertEqual(self.portal.post(reverse("status-invite")).status_code,403)
        first=issue(self.a)
        csrf=self.sign_in(self.a)
        response=self.portal.post(reverse("status-invite"),{"csrfmiddlewaretoken":csrf})
        self.assertEqual(response.status_code,200)
        self.assertContains(response,"一次性状态登记码")
        self.assertEqual(self.register(first).status_code,403)
        self.assertEqual(StatusInvitation.objects.filter(owner=self.a,expires_at__gt=timezone.now(),used_at__isnull=True).count(),1)
