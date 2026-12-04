"""Account-owned, read-only controller access. No device commands."""
import hashlib
import secrets
from datetime import timedelta
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import JsonResponse, Http404
from django.shortcuts import render, redirect
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods, require_POST
from .models import ControllerGrant, AccountDeviceStatus, WorkspaceListing

def digest(value):
    return hashlib.sha256(value.encode("utf-8")).hexdigest()

@login_required
@never_cache
@require_http_methods(["GET"])
def controller_page(request):
    grants=ControllerGrant.objects.filter(owner=request.user,revoked_at__isnull=True,expires_at__gt=timezone.now()).order_by("-created_at")[:20]
    return render(request,"controller.html",{"grants":grants})

@login_required
@never_cache
@require_POST
def issue_controller(request):
    now=timezone.now()
    key=secrets.token_urlsafe(32)
    with transaction.atomic():
        # One active read-only controller grant per account for this preview.
        ControllerGrant.objects.filter(owner=request.user,revoked_at__isnull=True).update(revoked_at=now)
        WorkspaceListing.objects.filter(grant__owner=request.user).delete()
        ControllerGrant.objects.create(owner=request.user,key_digest=digest(key),expires_at=now+timedelta(hours=8),allow_probe=request.POST.get("allow_probe")=="1",allow_workspace_listing=request.POST.get("allow_workspace_listing")=="1")
    return render(request,"controller.html",{"issued_key":key,"grants":ControllerGrant.objects.filter(owner=request.user,revoked_at__isnull=True,expires_at__gt=timezone.now()).order_by("-created_at")[:20]})

@login_required
@require_POST
def revoke_controller(request, grant_id):
    updated=ControllerGrant.objects.filter(id=grant_id,owner=request.user,revoked_at__isnull=True).update(revoked_at=timezone.now())
    if updated!=1:
        raise Http404
    WorkspaceListing.objects.filter(grant_id=grant_id).delete()
    return redirect("controller-page")

@never_cache
@require_http_methods(["GET"])
def controller_devices(request):
    # Separate bearer credential; browser sessions and device credentials do not grant access.
    if request.COOKIES or request.headers.get("Origin"):
        return JsonResponse({"error":"controller client required"},status=403)
    header=request.headers.get("Authorization","")
    if not header.startswith("Bearer ") or not 32<=len(header[7:])<=64:
        return JsonResponse({"error":"controller authorization required"},status=401)
    grant=ControllerGrant.objects.filter(key_digest=digest(header[7:]),revoked_at__isnull=True,expires_at__gt=timezone.now(),owner__is_active=True).first()
    if grant is None:
        return JsonResponse({"error":"controller authorization invalid"},status=401)
    records=AccountDeviceStatus.objects.filter(owner=grant.owner,revoked_at__isnull=True)
    return JsonResponse({"scope":"device-status:read","devices":[{"id":str(d.id),"name":d.label,"platform":d.platform,"status":d.connection_state,"last_seen":d.last_seen_at.isoformat() if d.last_seen_at else None} for d in records]})
