import hashlib
import secrets
from datetime import timedelta
from django.contrib.auth.models import User
from django.test import TestCase, Client
from django.urls import reverse
from django.utils import timezone
from .models import Invitation, InventoryDevice

PASSWORD = "Synthetic-Only!41-Jade"

def invitation(expired=False):
    code = secrets.token_urlsafe(32)
    item = Invitation.objects.create(digest=hashlib.sha256(code.encode()).hexdigest(), expires_at=timezone.now()+timedelta(hours=-1 if expired else 1))
    return code,item

class AccountAcceptanceTests(TestCase):
    def register(self, name, code):
        return self.client.post(reverse("register"), {"username":name,"password1":PASSWORD,"password2":PASSWORD,"invite":code})

    def test_invitation_is_single_use_and_password_is_hashed(self):
        code, record = invitation()
        response = self.register("qa-alice",code)
        self.assertRedirects(response, reverse("login"))
        user=User.objects.get(username="qa-alice")
        self.assertNotEqual(user.password,PASSWORD)
        self.assertTrue(user.check_password(PASSWORD))
        record.refresh_from_db()
        self.assertIsNotNone(record.used_at)
        self.assertContains(self.register("qa-replay",code),"邀请码无效")
        self.assertFalse(User.objects.filter(username="qa-replay").exists())

    def test_expired_invalid_invites_do_not_create_accounts(self):
        code, _ = invitation(expired=True)
        self.assertContains(self.register("qa-expired",code),"邀请码无效")
        self.assertContains(self.register("qa-invalid",secrets.token_urlsafe(32)),"邀请码无效")
        self.assertEqual(User.objects.count(),0)

    def test_authentication_csrf_logout_and_session(self):
        user=User.objects.create_user("qa-alice",password=PASSWORD)
        client=Client(enforce_csrf_checks=True)
        self.assertEqual(client.get(reverse("inventory")).status_code,302)
        page=client.get(reverse("login"))
        self.assertEqual(page.status_code,200)
        self.assertIn("no-store",page.headers["Cache-Control"])
        self.assertIn("frame-ancestors 'none'",page.headers["Content-Security-Policy"])
        data={"username":user.username,"password":PASSWORD}
        self.assertEqual(client.post(reverse("login"),data).status_code,403)
        data["csrfmiddlewaretoken"]=client.cookies["flint_remote_account_csrf"].value
        response=client.post(reverse("login"),data)
        self.assertRedirects(response,reverse("inventory"))
        self.assertTrue(client.cookies["flint_remote_account_session"]["httponly"])
        self.assertEqual(client.get(reverse("inventory")).status_code,200)
        self.assertEqual(client.get(reverse("logout")).status_code,405)
        self.assertEqual(client.post(reverse("logout")).status_code,403)
        response=client.post(reverse("logout"),{"csrfmiddlewaretoken":client.cookies["flint_remote_account_csrf"].value})
        self.assertEqual(response.status_code,302)
        self.assertEqual(client.get(reverse("inventory")).status_code,302)

    def test_account_data_isolation_and_no_remote_access(self):
        a=User.objects.create_user("qa-alice",password=PASSWORD)
        b=User.objects.create_user("qa-bob",password=PASSWORD)
        self.client.force_login(a,backend="django.contrib.auth.backends.ModelBackend")
        self.assertEqual(self.client.post(reverse("inventory"),{"label":"Alice device","platform":"Linux","owner":b.pk,"status":"online"}).status_code,302)
        record=InventoryDevice.objects.get(label="Alice device")
        self.assertEqual(record.owner_id,a.pk)
        other=InventoryDevice.objects.create(owner=b,label="Bob private device",platform="Windows")
        response=self.client.get(reverse("inventory"))
        self.assertContains(response,"Alice device")
        self.assertNotContains(response,"Bob private device")
        self.assertContains(response,"未启用")
        self.assertEqual(self.client.post(reverse("remove-device",args=[other.id])).status_code,404)
        self.assertEqual(self.client.get(reverse("remove-device",args=[record.id])).status_code,405)
        self.assertTrue(InventoryDevice.objects.filter(pk=other.pk).exists())
        self.assertEqual(self.client.post(reverse("remove-device",args=[record.id])).status_code,302)
        self.assertFalse(InventoryDevice.objects.filter(pk=record.pk).exists())
        self.client.force_login(b,backend="django.contrib.auth.backends.ModelBackend")
        self.assertContains(self.client.get(reverse("inventory")),"Bob private device")

    def test_login_throttling_blocks_repeated_failures(self):
        User.objects.create_user("qa-locked",password=PASSWORD)
        statuses=[]
        for _ in range(5):
            r=self.client.post(reverse("login"),{"username":"qa-locked","password":"Wrong-synthetic-value"})
            statuses.append(r.status_code)
        self.assertIn(429,statuses)
        r=self.client.post(reverse("login"),{"username":"qa-locked","password":PASSWORD})
        self.assertEqual(r.status_code,429)

    def test_templates_escape_device_name(self):
        a=User.objects.create_user("qa-escape",password=PASSWORD)
        InventoryDevice.objects.create(owner=a,label='<script>alert("test")</script>',platform="Other")
        self.client.force_login(a,backend="django.contrib.auth.backends.ModelBackend")
        response=self.client.get(reverse("inventory"))
        self.assertNotContains(response,'<script>alert("test")</script>')
        self.assertContains(response,"&lt;script&gt;")
