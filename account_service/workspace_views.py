"""Dedicated read-only workspace listing, without remote paths or commands."""
from datetime import timedelta
import unicodedata
from django.db import transaction
from django.db.models import F
from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST, require_GET
from .models import ControllerGrant, AccountDeviceStatus, WorkspaceListing
from .status_views import authorized_status_record, body, error, digest

def grant_for(request):
    if request.COOKIES or request.headers.get("Origin"):
        return None
    header=request.headers.get("Authorization","")
    if not header.startswith("Bearer ") or not 32<=len(header[7:])<=64:
        return None
    return ControllerGrant.objects.filter(key_digest=digest(header[7:]),revoked_at__isnull=True,expires_at__gt=timezone.now(),owner__is_active=True,allow_workspace_listing=True).first()

def valid_entries(data):
    if not isinstance(data,list) or len(data)>32:
        return False
    seen=set()
    for item in data:
        if not isinstance(item,dict) or set(item)!={"name","kind"} or item["kind"] not in ("file","directory"):
            return False
        name=item["name"]
        if not isinstance(name,str) or not 1<=len(name)<=120 or name.startswith(".") or "/" in name or "\\" in name or any(unicodedata.category(c).startswith("C") for c in name) or name in seen:
            return False
        seen.add(name)
    return True

def pending(device,now):
    return WorkspaceListing.objects.filter(device=device,expires_at__gt=now,responded_at__isnull=True,grant__revoked_at__isnull=True,grant__expires_at__gt=now,grant__owner__is_active=True,grant__allow_workspace_listing=True)

@csrf_exempt
@require_POST
@never_cache
def request_listing(request,device_id):
    try:
        body(request,[])
    except (ValueError,TypeError):
        return error(400,"empty JSON object required")
    grant=grant_for(request)
    if not grant:
        return error(403,"workspace listing authorization required")
    now=timezone.now()
    with transaction.atomic():
        selected=AccountDeviceStatus.objects.filter(id=device_id,owner=grant.owner,allow_workspace_listing=True,revoked_at__isnull=True,disconnected_at__isnull=True,key_expires_at__gt=now,last_seen_at__gte=now-timedelta(seconds=90))
        device=selected.first()
        if not device or selected.update(last_seen_at=F("last_seen_at"))!=1:
            return error(404,"authorized workspace device unavailable")
        if not ControllerGrant.objects.filter(pk=grant.pk,revoked_at__isnull=True,expires_at__gt=now,owner__is_active=True,allow_workspace_listing=True).exists():
            return error(403,"workspace listing authorization required")
        if WorkspaceListing.objects.filter(device=device,created_at__gte=now-timedelta(seconds=20)).exists():
            return error(429,"listing cooling down")
        # Only one recent result per device. Never keep a history of filenames.
        WorkspaceListing.objects.filter(device=device).delete()
        job=WorkspaceListing.objects.create(device=device,grant=grant,expires_at=now+timedelta(seconds=20))
    return JsonResponse({"request_id":str(job.id),"expires_in":20},status=201)

@require_GET
@never_cache
def listing_result(request,listing_id):
    grant=grant_for(request)
    if not grant:
        return error(403,"workspace listing authorization required")
    now=timezone.now()
    job=WorkspaceListing.objects.filter(id=listing_id,grant=grant,device__owner=grant.owner,device__allow_workspace_listing=True,device__revoked_at__isnull=True,device__disconnected_at__isnull=True,device__key_expires_at__gt=now).first()
    if not job:
        return error(404,"listing unavailable")
    if job.expires_at<=now:
        WorkspaceListing.objects.filter(pk=job.pk).update(result=None)
        return JsonResponse({"status":"expired"})
    if job.responded_at:
        # Single-read delivery: remove the names after retrieval.
        with transaction.atomic():
            eligible=WorkspaceListing.objects.filter(pk=job.pk,result__isnull=False,expires_at__gt=now,grant__revoked_at__isnull=True,grant__expires_at__gt=now,grant__owner__is_active=True,grant__allow_workspace_listing=True,device__allow_workspace_listing=True,device__revoked_at__isnull=True,device__disconnected_at__isnull=True,device__key_expires_at__gt=now)
            delivered=eligible.first()
            if not delivered:
                return error(404,"listing already delivered")
            result=delivered.result
            if eligible.update(result=None)!=1:
                return error(404,"listing already delivered")
        return JsonResponse({"status":"responded","device_id":str(job.device_id),**result})
    return JsonResponse({"status":"pending"})

@csrf_exempt
@require_POST
@never_cache
def poll_listing(request):
    try:
        body(request,[])
    except (ValueError,TypeError):
        return error(400,"empty JSON object required")
    device=authorized_status_record(request)
    if not device or not device.allow_workspace_listing:
        return error(403,"device has not shared a workspace")
    now=timezone.now()
    WorkspaceListing.objects.filter(device=device,expires_at__lte=now,result__isnull=False).update(result=None)
    job=pending(device,now).order_by("created_at").first()
    return JsonResponse({"request_id":str(job.id) if job else None})

@csrf_exempt
@require_POST
@never_cache
def reply_listing(request,listing_id):
    try:
        data=body(request,["entries","truncated","available"])
        if type(data["truncated"]) is not bool or type(data["available"]) is not bool or not valid_entries(data["entries"]) or (not data["available"] and (data["entries"] or data["truncated"])):
            raise ValueError
    except (ValueError,TypeError):
        return error(400,"invalid bounded workspace listing")
    device=authorized_status_record(request)
    if not device or not device.allow_workspace_listing:
        return error(403,"device has not shared a workspace")
    now=timezone.now()
    updated=pending(device,now).filter(id=listing_id,device__revoked_at__isnull=True,device__disconnected_at__isnull=True,device__key_expires_at__gt=now,device__allow_workspace_listing=True,device__status_key_digest=device.status_key_digest).update(responded_at=now,result=data)
    if updated!=1:
        return error(404,"listing unavailable")
    return JsonResponse({"status":"accepted"})
