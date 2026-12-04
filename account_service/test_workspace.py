from datetime import timedelta
from django.contrib.auth.models import User
from django.test import TestCase, Client
from django.urls import reverse
from django.utils import timezone
from .models import AccountDeviceStatus, ControllerGrant, WorkspaceListing
from .controller_views import digest

class WorkspaceTests(TestCase):
    def setUp(self):
        self.owner=User.objects.create_user("workspace-owner")
        self.other=User.objects.create_user("workspace-other")
        now=timezone.now()
        self.gk="a"*43
        self.dk="b"*43
        self.other_key="c"*43
        self.grant=ControllerGrant.objects.create(owner=self.owner,key_digest=digest(self.gk),allow_workspace_listing=True,expires_at=now+timedelta(hours=1))
        self.device=AccountDeviceStatus.objects.create(owner=self.owner,label="Synthetic workspace",platform="Windows",allow_workspace_listing=True,last_seen_at=now,key_expires_at=now+timedelta(hours=1),status_key_digest=digest(self.dk))
        self.other_device=AccountDeviceStatus.objects.create(owner=self.other,label="Other account",platform="Linux",allow_workspace_listing=True,last_seen_at=now,key_expires_at=now+timedelta(hours=1),status_key_digest=digest(self.other_key))
        self.client=Client(enforce_csrf_checks=True)
        self.fixture={"available":True,"truncated":False,"entries":[{"name":"sample.txt","kind":"file"},{"name":"docs","kind":"directory"}]}

    def post(self,name,key,args=(),data=None,**headers):
        return self.client.post(reverse(name,args=args),{} if data is None else data,content_type="application/json",HTTP_AUTHORIZATION="Bearer "+key,**headers)

    def start(self):
        return self.post("workspace-request",self.gk,[self.device.id])

    def result(self,job,key=None):
        return self.client.get(reverse("workspace-result",args=[job]),HTTP_AUTHORIZATION="Bearer "+(key or self.gk))

    def test_listing_round_trip_and_single_delivery(self):
        response=self.start()
        self.assertEqual(response.status_code,201)
        job=response.json()["request_id"]
        self.assertEqual(self.result(job).json(),{"status":"pending"})
        self.assertEqual(self.post("workspace-poll",self.dk).json(),{"request_id":job})
        self.assertEqual(self.post("workspace-reply",self.dk,[job],data=self.fixture).json(),{"status":"accepted"})
        value=self.result(job).json()
        self.assertEqual(value,{"status":"responded","device_id":str(self.device.id),**self.fixture})
        self.assertIsNone(WorkspaceListing.objects.get(id=job).result)
        self.assertEqual(self.result(job).status_code,404)
        self.assertEqual(self.post("workspace-reply",self.dk,[job],data=self.fixture).status_code,404)
        self.assertEqual(self.start().status_code,429)

    def test_scope_and_cross_account_denial(self):
        self.device.allow_workspace_listing=False
        self.device.save(update_fields=["allow_workspace_listing"])
        self.assertEqual(self.start().status_code,404)
        self.assertEqual(self.post("workspace-poll",self.dk).status_code,403)
        self.device.allow_workspace_listing=True
        self.device.save(update_fields=["allow_workspace_listing"])
        self.grant.allow_workspace_listing=False
        self.grant.save(update_fields=["allow_workspace_listing"])
        self.assertEqual(self.start().status_code,403)
        self.grant.allow_workspace_listing=True
        self.grant.save(update_fields=["allow_workspace_listing"])
        self.assertEqual(self.post("workspace-request",self.gk,[self.other_device.id]).status_code,404)
        job=self.start().json()["request_id"]
        self.assertEqual(self.post("workspace-poll",self.other_key).json(),{"request_id":None})
        self.assertEqual(self.post("workspace-reply",self.other_key,[job],data=self.fixture).status_code,404)
        self.assertEqual(self.result(job,self.dk).status_code,403)

    def test_paths_payloads_and_hidden_entries_denied(self):
        self.assertEqual(self.post("workspace-request",self.gk,[self.device.id],data={"path":"/"}).status_code,400)
        job=self.start().json()["request_id"]
        for name in ["../secret",".hidden","folder/name","folder\\name","bad\nname"]:
            bad={"available":True,"truncated":False,"entries":[{"name":name,"kind":"file"}]}
            self.assertEqual(self.post("workspace-reply",self.dk,[job],data=bad).status_code,400)
        bad={**self.fixture,"entries":[{"name":"sample.txt","kind":"file","content":"forbidden"}]}
        self.assertEqual(self.post("workspace-reply",self.dk,[job],data=bad).status_code,400)
        self.assertEqual(self.post("workspace-reply",self.dk,[job],data={**self.fixture,"available":False}).status_code,400)
        self.assertEqual(self.post("workspace-poll",self.dk,HTTP_ORIGIN="https://foreign.test").status_code,403)

    def test_expiry_and_revocation(self):
        job=self.start().json()["request_id"]
        self.assertEqual(self.post("workspace-reply",self.dk,[job],data=self.fixture).status_code,200)
        WorkspaceListing.objects.filter(id=job).update(expires_at=timezone.now()-timedelta(seconds=1))
        self.assertEqual(self.result(job).json(),{"status":"expired"})
        self.assertIsNone(WorkspaceListing.objects.get(id=job).result)
        self.grant.revoked_at=timezone.now()
        self.grant.save(update_fields=["revoked_at"])
        self.assertEqual(self.result(job).status_code,403)
        self.assertEqual(self.post("workspace-poll",self.dk).json(),{"request_id":None})

    def test_disconnect_removes_stored_listing(self):
        job=self.start().json()["request_id"]
        self.assertEqual(self.post("workspace-reply",self.dk,[job],data=self.fixture).status_code,200)
        self.assertEqual(self.post("status-disconnect",self.dk).status_code,200)
        self.assertFalse(WorkspaceListing.objects.filter(id=job).exists())
        self.assertEqual(self.result(job).status_code,404)
