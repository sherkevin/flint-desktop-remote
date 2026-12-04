from datetime import timedelta
from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from .models import AccountDeviceStatus, InventoryDevice

class DevicePresentationTests(TestCase):
    def setUp(self):
        self.owner=User.objects.create_user("ui-owner")
        self.other=User.objects.create_user("ui-other")
        self.client.force_login(self.owner, backend="django.contrib.auth.backends.ModelBackend")
        now=timezone.now()
        for label,platform,seen in [
            ("Fixture Windows","Windows",now),
            ("Fixture macOS","macOS",now-timedelta(minutes=3)),
            ("Fixture Linux","Linux",now),
        ]:
            AccountDeviceStatus.objects.create(owner=self.owner,label=label,platform=platform,last_seen_at=seen,key_expires_at=now+timedelta(hours=1))
        AccountDeviceStatus.objects.create(owner=self.other,label="Other private machine",platform="Linux",last_seen_at=now,key_expires_at=now+timedelta(hours=1))
        InventoryDevice.objects.create(owner=self.owner,label="Manual only",platform="Windows")

    def test_groups_counts_and_owner_filter(self):
        response=self.client.get(reverse("inventory"))
        self.assertEqual(response.status_code,200)
        self.assertEqual(response.context["online_count"],2)
        self.assertEqual([(g["name"],g["count"]) for g in response.context["platform_groups"]],[("Windows",1),("macOS",1),("Linux",1)])
        self.assertContains(response,"Fixture Windows")
        self.assertContains(response,"Fixture macOS")
        self.assertContains(response,"Fixture Linux")
        self.assertContains(response,"离线")
        self.assertNotContains(response,"Other private machine")
        self.assertContains(response,"手工设备目录（非在线设备）")
        self.assertContains(response,"Manual only")

    def test_platform_filter_only_changes_visible_status_rows(self):
        response=self.client.get(reverse("inventory"),{"platform":"linux"})
        self.assertEqual(response.context["active_platform"],"linux")
        self.assertContains(response,"Fixture Linux")
        self.assertNotContains(response,"Fixture Windows")
        self.assertNotContains(response,"Fixture macOS")
        self.assertNotContains(response,"Other private machine")
        self.assertEqual(response.context["online_count"],2)
        response=self.client.get(reverse("inventory"),{"platform":"other"})
        self.assertContains(response,"此系统暂无设备")
        response=self.client.get(reverse("inventory"),{"platform":"invalid"})
        self.assertEqual(response.context["active_platform"],"all")

    def test_add_device_prefills_platform_specific_instructions(self):
        response=self.client.post(reverse("status-invite"),{"platform":"macos"})
        self.assertEqual(response.status_code,200)
        self.assertEqual(response.context["active_platform"],"macos")
        self.assertContains(response,'data-platform-tab="windows"')
        self.assertContains(response,'data-platform-panel="macos"')
        self.assertContains(response,r"node .\status-client.mjs")
        self.assertContains(response,"node ./status-client.mjs")
        self.assertContains(response,"一次性状态登记码")
        response=self.client.post(reverse("status-invite"),{"platform":"other"})
        self.assertEqual(response.context["active_platform"],"windows")

    def test_script_is_served_with_same_origin_policy(self):
        response=self.client.get(reverse("account-js"))
        self.assertEqual(response.status_code,200)
        self.assertIn("application/javascript",response.headers["Content-Type"])
        self.assertIn("script-src 'self'",response.headers["Content-Security-Policy"])
