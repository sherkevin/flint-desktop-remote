from datetime import timedelta
from django.contrib.auth.models import User
from django.test import TestCase, Client
from django.urls import reverse
from django.utils import timezone
from .models import AccountDeviceStatus, ControllerGrant, PresenceProbe, StatusInvitation
from .controller_views import digest

class ProbeTests(TestCase):
    def setUp(self):
        self.owner=User.objects.create_user("probe-owner")
        self.other=User.objects.create_user("probe-other")
        now=timezone.now()
        self.controller_key="a"*43
        self.device_key="b"*43
        self.other_key="c"*43
        self.grant=ControllerGrant.objects.create(owner=self.owner,key_digest=digest(self.controller_key),allow_probe=True,expires_at=now+timedelta(hours=1))
        self.device=AccountDeviceStatus.objects.create(owner=self.owner,label="Synthetic probe",platform="Windows",allow_probe=True,last_seen_at=now,key_expires_at=now+timedelta(hours=1),status_key_digest=digest(self.device_key))
        self.other_device=AccountDeviceStatus.objects.create(owner=self.other,label="Other account",platform="Linux",allow_probe=True,last_seen_at=now,key_expires_at=now+timedelta(hours=1),status_key_digest=digest(self.other_key))
        self.client=Client(enforce_csrf_checks=True)

    def post(self,name,key,args=(),data=None,**headers):
        return self.client.post(reverse(name,args=args),{} if data is None else data,content_type="application/json",HTTP_AUTHORIZATION="Bearer "+key,**headers)

    def start(self):
        return self.post("probe-start",self.controller_key,[self.device.id])

    def result(self,probe,key=None):
        return self.client.get(reverse("probe-result",args=[probe]),HTTP_AUTHORIZATION="Bearer "+(key or self.controller_key))

    def test_actual_challenge_acknowledgement_and_replay(self):
        response=self.start()
        self.assertEqual(response.status_code,201)
        probe=response.json()["probe_id"]
        self.assertEqual(self.result(probe).json(),{"status":"pending"})
        self.assertEqual(self.post("probe-poll",self.device_key).json(),{"probe_id":probe})
        self.assertEqual(self.post("probe-reply",self.device_key,[probe]).json(),{"status":"acknowledged"})
        result=self.result(probe).json()
        self.assertEqual(result["status"],"responded")
        self.assertEqual(result["device_id"],str(self.device.id))
        self.assertGreaterEqual(result["round_trip_ms"],0)
        self.assertEqual(self.post("probe-poll",self.device_key).json(),{"probe_id":None})
        self.assertEqual(self.post("probe-reply",self.device_key,[probe]).status_code,404)
        self.assertEqual(self.start().status_code,429)

    def test_both_consents_required(self):
        self.device.allow_probe=False
        self.device.save(update_fields=["allow_probe"])
        self.assertEqual(self.start().status_code,404)
        self.assertEqual(self.post("probe-poll",self.device_key).status_code,403)
        self.device.allow_probe=True
        self.device.save(update_fields=["allow_probe"])
        self.grant.allow_probe=False
        self.grant.save(update_fields=["allow_probe"])
        self.assertEqual(self.start().status_code,403)

    def test_no_cross_account_device_or_controller_access(self):
        self.assertEqual(self.post("probe-start",self.controller_key,[self.other_device.id]).status_code,404)
        probe=self.start().json()["probe_id"]
        self.assertEqual(self.post("probe-poll",self.other_key).json(),{"probe_id":None})
        self.assertEqual(self.post("probe-reply",self.other_key,[probe]).status_code,404)
        self.assertEqual(self.result(probe,self.device_key).status_code,403)
        self.assertEqual(self.post("probe-poll",self.controller_key).status_code,403)
        self.assertEqual(self.post("probe-poll",self.device_key,HTTP_ORIGIN="https://foreign.test").status_code,403)

    def test_expired_or_revoked_request_never_acknowledges(self):
        probe=self.start().json()["probe_id"]
        PresenceProbe.objects.filter(id=probe).update(expires_at=timezone.now()-timedelta(seconds=1))
        self.assertEqual(self.result(probe).json(),{"status":"expired"})
        self.assertEqual(self.post("probe-poll",self.device_key).json(),{"probe_id":None})
        self.assertEqual(self.post("probe-reply",self.device_key,[probe]).status_code,404)
        PresenceProbe.objects.filter(id=probe).update(expires_at=timezone.now()+timedelta(seconds=10))
        self.grant.revoked_at=timezone.now()
        self.grant.save(update_fields=["revoked_at"])
        self.assertEqual(self.result(probe).status_code,403)
        self.assertEqual(self.post("probe-poll",self.device_key).json(),{"probe_id":None})
        self.assertEqual(self.post("probe-reply",self.device_key,[probe]).status_code,404)

    def test_device_revocation_and_payload_rejection(self):
        self.assertEqual(self.post("probe-start",self.controller_key,[self.device.id],data={"unexpected":"value"}).status_code,400)
        probe=self.start().json()["probe_id"]
        self.assertEqual(self.post("probe-reply",self.device_key,[probe],data={"unexpected":"value"}).status_code,400)
        self.device.revoked_at=timezone.now()
        self.device.save(update_fields=["revoked_at"])
        self.assertEqual(self.result(probe).status_code,404)
        self.assertEqual(self.post("probe-poll",self.device_key).status_code,403)
        self.assertEqual(self.post("probe-reply",self.device_key,[probe]).status_code,403)

    def test_registration_is_opt_in(self):
        code="x"*43
        StatusInvitation.objects.create(owner=self.owner,digest=digest(code),expires_at=timezone.now()+timedelta(minutes=5))
        r=self.client.post(reverse("status-register"),{"code":code,"label":"No probe","platform":"Linux","consent":True},content_type="application/json")
        self.assertEqual(r.status_code,201)
        self.assertFalse(AccountDeviceStatus.objects.get(id=r.json()["device_id"]).allow_probe)
        code2="y"*43
        StatusInvitation.objects.create(owner=self.owner,digest=digest(code2),expires_at=timezone.now()+timedelta(minutes=5))
        r=self.client.post(reverse("status-register"),{"code":code2,"label":"Explicit probe","platform":"Linux","consent":True,"allow_probe":True},content_type="application/json")
        self.assertEqual(r.status_code,201)
        self.assertTrue(AccountDeviceStatus.objects.get(id=r.json()["device_id"]).allow_probe)
