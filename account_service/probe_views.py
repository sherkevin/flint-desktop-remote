"""A fixed presence challenge, not a remote command or general task queue."""
from datetime import timedelta
from django.db import transaction
from django.db.models import F
from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST, require_GET
from .models import ControllerGrant, AccountDeviceStatus, PresenceProbe
from .status_views import authorized_status_record, body, error, digest

def grant_for(request):
    if request.COOKIES or request.headers.get("Origin"):
        return None
    header=request.headers.get("Authorization","")
    if not header.startswith("Bearer ") or not 32<=len(header[7:])<=64:
        return None
    return ControllerGrant.objects.filter(key_digest=digest(header[7:]),revoked_at__isnull=True,expires_at__gt=timezone.now(),owner__is_active=True,allow_probe=True).first()

def pending(device, now):
    return PresenceProbe.objects.filter(device=device,expires_at__gt=now,responded_at__isnull=True,grant__revoked_at__isnull=True,grant__expires_at__gt=now,grant__owner__is_active=True,grant__allow_probe=True)

@csrf_exempt
@require_POST
@never_cache
def start_probe(request, device_id):
    try:
        body(request,[])
    except (ValueError,TypeError):
        return error(400,"empty JSON object required")
    grant=grant_for(request)
    if not grant:
        return error(403,"probe authorization required")
    now=timezone.now()
    with transaction.atomic():
        # Serialize writes to the device row; never queue an arbitrary action.
        selected=AccountDeviceStatus.objects.filter(id=device_id,owner=grant.owner,allow_probe=True,revoked_at__isnull=True,disconnected_at__isnull=True,key_expires_at__gt=now,last_seen_at__gte=now-timedelta(seconds=90))
        device=selected.first()
        if not device:
            return error(404,"authorized online probe device unavailable")
        if selected.update(last_seen_at=F('last_seen_at'))!=1:
            return error(404,"device unavailable")
        if not ControllerGrant.objects.filter(pk=grant.pk,revoked_at__isnull=True,expires_at__gt=now,owner__is_active=True,allow_probe=True).exists():
            return error(403,"probe authorization required")
        if PresenceProbe.objects.filter(device=device,created_at__gte=now-timedelta(seconds=20)).exists() or pending(device,now).exists():
            return error(429,"probe already pending or cooling down")
        probe=PresenceProbe.objects.create(device=device,grant=grant,expires_at=now+timedelta(seconds=20))
    return JsonResponse({"probe_id":str(probe.id),"expires_in":20},status=201)

@require_GET
@never_cache
def probe_result(request, probe_id):
    grant=grant_for(request)
    if not grant:
        return error(403,"probe authorization required")
    probe=PresenceProbe.objects.filter(id=probe_id,grant=grant,device__owner=grant.owner,device__revoked_at__isnull=True,device__disconnected_at__isnull=True,device__key_expires_at__gt=timezone.now()).first()
    if not probe:
        return error(404,"probe unavailable")
    if probe.responded_at:
        return JsonResponse({"status":"responded","device_id":str(probe.device_id),"round_trip_ms":max(0,int((probe.responded_at-probe.created_at).total_seconds()*1000))})
    return JsonResponse({"status":"expired" if probe.expires_at<=timezone.now() else "pending"})

@csrf_exempt
@require_POST
@never_cache
def poll_probe(request):
    try:
        body(request,[])
    except (ValueError,TypeError):
        return error(400,"empty JSON object required")
    device=authorized_status_record(request)
    if not device or not device.allow_probe:
        return error(403,"device has not authorized probes")
    now=timezone.now()
    probe=pending(device,now).order_by("created_at").first()
    return JsonResponse({"probe_id":str(probe.id) if probe else None})

@csrf_exempt
@require_POST
@never_cache
def reply_probe(request, probe_id):
    try:
        body(request,[])
    except (ValueError,TypeError):
        return error(400,"empty JSON object required")
    device=authorized_status_record(request)
    if not device or not device.allow_probe:
        return error(403,"device has not authorized probes")
    now=timezone.now()
    updated=pending(device,now).filter(id=probe_id,device__revoked_at__isnull=True,device__disconnected_at__isnull=True,device__key_expires_at__gt=now,device__allow_probe=True,device__status_key_digest=device.status_key_digest).update(responded_at=now)
    if updated!=1:
        return error(404,"probe unavailable")
    return JsonResponse({"status":"acknowledged"})
