from datetime import timedelta
from django.contrib.auth.models import User
from django.test import TestCase, Client
from django.urls import reverse
from django.utils import timezone
from .models import AccountDeviceStatus, ControllerGrant
from .controller_views import digest

class ControllerAcceptance(TestCase):
    def setUp(self):
        self.owner=User.objects.create_user("controller-owner")
        self.other=User.objects.create_user("controller-other")
        self.browser=Client(enforce_csrf_checks=True)
        self.machine=Client(enforce_csrf_checks=True)
        now=timezone.now()
        self.a=AccountDeviceStatus.objects.create(owner=self.owner,label="Synthetic Windows",platform="Windows",last_seen_at=now,key_expires_at=now+timedelta(hours=1))
        self.b=AccountDeviceStatus.objects.create(owner=self.other,label="Other account",platform="Linux",last_seen_at=now,key_expires_at=now+timedelta(hours=1))

    def login(self,user):
        self.browser.force_login(user,backend="django.contrib.auth.backends.ModelBackend")
        self.browser.get(reverse("controller-page"))
        return self.browser.cookies["flint_remote_account_csrf"].value

    def issue(self):
        csrf=self.login(self.owner)
        self.assertEqual(self.browser.post(reverse("controller-issue")).status_code,403)
        response=self.browser.post(reverse("controller-issue"),{"csrfmiddlewaretoken":csrf})
        self.assertEqual(response.status_code,200)
        self.assertIn("no-store",response.headers["Cache-Control"])
        key=response.context["issued_key"]
        grant=ControllerGrant.objects.get(key_digest=digest(key))
        self.assertEqual(grant.owner,self.owner)
        self.assertNotEqual(grant.key_digest,key)
        return key,grant

    def devices(self,key):
        return self.machine.get(reverse("controller-devices"),HTTP_AUTHORIZATION="Bearer "+key)

    def test_only_owned_device_status_is_returned(self):
        key,grant=self.issue()
        r=self.devices(key)
        self.assertEqual(r.status_code,200)
        data=r.json()
        self.assertEqual(data["scope"],"device-status:read")
        self.assertEqual([d["id"] for d in data["devices"]],[str(self.a.id)])
        self.assertEqual(set(data["devices"][0]),{"id","name","platform","status","last_seen"})
        self.assertEqual(data["devices"][0]["platform"],"Windows")
        self.assertNotContains(r,"Other account")
        self.assertNotContains(r,key)
        self.assertEqual(self.machine.post(reverse("controller-devices")).status_code,403)
        self.assertEqual(self.machine.head(reverse("controller-devices")).status_code,405)

    def test_anonymous_and_device_keys_cannot_query_account(self):
        key,grant=self.issue()
        self.assertEqual(self.machine.get(reverse("controller-devices")).status_code,401)
        self.assertEqual(self.devices("z"*43).status_code,401)
        self.assertEqual(self.browser.get(reverse("controller-devices"),HTTP_AUTHORIZATION="Bearer "+key).status_code,403)
        self.assertEqual(self.machine.get(reverse("controller-devices"),HTTP_AUTHORIZATION="Bearer "+key,HTTP_ORIGIN="https://foreign.test").status_code,403)
        self.assertEqual(self.machine.post(reverse("status-heartbeat"),{},content_type="application/json",HTTP_AUTHORIZATION="Bearer "+key).status_code,401)

    def test_revocation_and_replacement(self):
        key,grant=self.issue()
        self.browser.logout()
        csrf=self.login(self.other)
        self.assertEqual(self.browser.post(reverse("controller-revoke",args=[grant.id]),{"csrfmiddlewaretoken":csrf}).status_code,404)
        self.assertEqual(self.devices(key).status_code,200)
        self.browser.logout()
        key2,grant2=self.issue()
        self.assertEqual(self.devices(key).status_code,401)
        self.assertEqual(self.devices(key2).status_code,200)
        csrf=self.browser.cookies["flint_remote_account_csrf"].value
        self.assertEqual(self.browser.post(reverse("controller-revoke",args=[grant2.id]),{"csrfmiddlewaretoken":csrf}).status_code,302)
        self.assertEqual(self.devices(key2).status_code,401)

    def test_expiry_and_inactive_owner(self):
        key,grant=self.issue()
        grant.expires_at=timezone.now()-timedelta(seconds=1)
        grant.save(update_fields=["expires_at"])
        self.assertEqual(self.devices(key).status_code,401)
        key2,grant2=self.issue()
        self.owner.is_active=False
        self.owner.save(update_fields=["is_active"])
        self.assertEqual(self.devices(key2).status_code,401)
