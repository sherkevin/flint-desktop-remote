"""Status registration only. No remote requests or commands are returned to devices."""
import hashlib
import json
import secrets
from datetime import timedelta
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import JsonResponse, Http404
from django.shortcuts import render, redirect
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST
from django.views.decorators.csrf import csrf_exempt
from .models import StatusInvitation, AccountDeviceStatus, InventoryDevice, WorkspaceListing
from .platforms import PLATFORMS, selected_platform

def digest(s):
    return hashlib.sha256(s.encode("utf-8")).hexdigest()

def error(status, message):
    return JsonResponse({"error":message}, status=status)

def body(request, keys):
    if request.content_type != "application/json" or len(request.body) > 4096:
        raise ValueError
    payload = json.loads(request.body)
    if not isinstance(payload,dict) or set(payload)!=set(keys):
        raise ValueError
    return payload

@login_required
@require_POST
@never_cache
def issue_status_invite(request):
    now=timezone.now()
    if AccountDeviceStatus.objects.filter(owner=request.user,revoked_at__isnull=True).count() >= 20:
        return render(request,"status-invite.html",{"error":"已达到 20 个设备的上限。"},status=409)
    code=secrets.token_urlsafe(32)
    with transaction.atomic():
        StatusInvitation.objects.filter(owner=request.user,used_at__isnull=True,expires_at__gt=now).update(expires_at=now)
        StatusInvitation.objects.create(owner=request.user,digest=digest(code),expires_at=now+timedelta(minutes=5))
    return render(request,"status-invite.html",{"code":code,"platform_options":PLATFORMS[:3],"active_platform":(request.POST.get("platform") if request.POST.get("platform") in ("windows","macos","linux") else "windows")})

@login_required
@require_POST
def revoke_status(request, device_id):
    count=AccountDeviceStatus.objects.filter(owner=request.user,id=device_id,revoked_at__isnull=True).update(revoked_at=timezone.now(),status_key_digest=None)
    if count!=1:
        raise Http404
    WorkspaceListing.objects.filter(device_id=device_id).delete()
    return redirect("inventory")

@csrf_exempt
@require_POST
@never_cache
def register_status(request):
    # This endpoint authenticates a one-time code, not a browser session.
    if request.headers.get("Origin") or request.COOKIES:
        return error(403,"device client required")
    try:
        data=json.loads(request.body)
        if request.content_type != "application/json" or len(request.body)>4096 or not isinstance(data,dict) or not {"code","label","platform","consent"} <= set(data) or set(data)-{"code","label","platform","consent","allow_probe","allow_workspace_listing"} or type(data.get("allow_probe",False)) is not bool or type(data.get("allow_workspace_listing",False)) is not bool:
            raise ValueError
        code,label,platform=data["code"],data["label"],data["platform"]
        if not isinstance(code,str) or not 32<=len(code)<=64 or not isinstance(label,str) or not 1<=len(label.strip())<=80 or platform not in dict(InventoryDevice.PLATFORMS) or data["consent"] is not True:
            raise ValueError
    except (ValueError,TypeError,KeyError):
        return error(400,"invalid registration")
    now=timezone.now()
    with transaction.atomic():
        item=StatusInvitation.objects.filter(digest=digest(code),used_at__isnull=True,expires_at__gt=now).first()
        if not item or not item.owner.is_active:
            return error(403,"invalid or expired invitation")
        if AccountDeviceStatus.objects.filter(owner=item.owner,revoked_at__isnull=True).count()>=20:
            return error(409,"device limit reached")
        if StatusInvitation.objects.filter(pk=item.pk,used_at__isnull=True,expires_at__gt=now).update(used_at=now)!=1:
            return error(403,"invitation already used")
        key=secrets.token_urlsafe(32)
        record=AccountDeviceStatus.objects.create(owner=item.owner,label=label.strip(),platform=platform,status_key_digest=digest(key),key_expires_at=now+timedelta(hours=8),last_seen_at=now,allow_probe=data.get("allow_probe",False),allow_workspace_listing=data.get("allow_workspace_listing",False))
    return JsonResponse({"device_id":str(record.id),"status_key":key,"expires_in":28800,"scope":"status-only"},status=201)

def authorized_status_record(request):
    # Status credentials cannot authenticate to the account site or authorize actions.
    if request.headers.get("Origin") or request.COOKIES:
        return None
    header=request.headers.get("Authorization","")
    if not header.startswith("Bearer "):
        return None
    key=header[7:]
    if not 32<=len(key)<=64:
        return None
    return AccountDeviceStatus.objects.filter(status_key_digest=digest(key),revoked_at__isnull=True,disconnected_at__isnull=True,key_expires_at__gt=timezone.now(),owner__is_active=True).first()

@csrf_exempt
@require_POST
@never_cache
def heartbeat(request):
    try:
        body(request,[])
    except (ValueError,TypeError):
        return error(400,"empty JSON object required")
    record=authorized_status_record(request)
    if not record:
        return error(401,"status credential invalid")
    changed=AccountDeviceStatus.objects.filter(pk=record.pk,revoked_at__isnull=True,disconnected_at__isnull=True,status_key_digest=record.status_key_digest,key_expires_at__gt=timezone.now()).update(last_seen_at=timezone.now())
    if changed!=1:
        return error(401,"status credential invalid")
    return JsonResponse({"status":"ok","scope":"status-only"})

@csrf_exempt
@require_POST
@never_cache
def disconnect(request):
    try:
        body(request,[])
    except (ValueError,TypeError):
        return error(400,"empty JSON object required")
    record=authorized_status_record(request)
    if not record:
        return error(401,"status credential invalid")
    changed=AccountDeviceStatus.objects.filter(pk=record.pk,revoked_at__isnull=True,status_key_digest=record.status_key_digest).update(disconnected_at=timezone.now(),status_key_digest=None)
    if changed!=1:
        return error(401,"status credential invalid")
    WorkspaceListing.objects.filter(device=record).delete()
    return JsonResponse({"status":"disconnected"})
