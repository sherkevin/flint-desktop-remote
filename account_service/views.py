import hashlib
from pathlib import Path
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView, LogoutView
from django.db import transaction, IntegrityError
from django.http import HttpResponse, Http404
from django.shortcuts import redirect, render
from django.utils import timezone
from django.views.decorators.http import require_http_methods, require_POST
from django.views.decorators.cache import never_cache
from .forms import AccountLoginForm, RegistrationForm, InventoryForm
from .models import Invitation, InventoryDevice, AccountDeviceStatus
from .platforms import PLATFORMS, selected_platform

class AccountLogin(LoginView):
    template_name = "login.html"
    authentication_form = AccountLoginForm
    redirect_authenticated_user = True
    def get_success_url(self):
        from django.urls import reverse
        return reverse("inventory")

class AccountLogout(LogoutView):
    http_method_names = ["post", "options"]

@never_cache
@require_http_methods(["GET", "POST"])
def register(request):
    if request.user.is_authenticated:
        return redirect("inventory")
    form = RegistrationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        digest = hashlib.sha256(form.cleaned_data["invite"].encode()).hexdigest()
        now = timezone.now()
        try:
            with transaction.atomic():
                consumed = Invitation.objects.filter(digest=digest, used_at__isnull=True, expires_at__gt=now).update(used_at=now)
                if consumed != 1:
                    form.add_error("invite", "邀请码无效、已使用或已过期。")
                else:
                    form.save()
                    return redirect("login")
        except IntegrityError:
            form.add_error("username", "账号无法创建，请更换账号名后重试。")
    return render(request,"register.html",{"form":form})

@login_required
@never_cache
@require_http_methods(["GET", "POST"])
def inventory(request):
    form = InventoryForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        if InventoryDevice.objects.filter(owner=request.user).count() >= 50:
            form.add_error(None, "设备目录最多 50 条记录。")
        else:
            obj = form.save(commit=False)
            obj.owner = request.user
            obj.save()
            return redirect("inventory")
    devices = InventoryDevice.objects.filter(owner=request.user)
    connected = list(AccountDeviceStatus.objects.filter(owner=request.user,revoked_at__isnull=True))
    active = selected_platform(request.GET.get("platform"))
    groups = []
    for platform in PLATFORMS:
        rows = [d for d in connected if d.platform == platform["name"]]
        groups.append({**platform, "rows": rows, "count": len(rows)})
    tabs = [{"name": "全部", "slug": "all", "count": len(connected)}] + groups
    groups = [g for g in groups if g["rows"] and (active == "all" or active == g["slug"])]
    return render(request,"inventory.html",{"form":form,"devices":devices,"connected_devices":connected,"platform_tabs":tabs,"platform_groups":groups,"active_platform":active,"online_count":sum(d.connection_state=="online" for d in connected),"platform_options":PLATFORMS[:3]})

@login_required
@require_POST
def remove_device(request, device_id):
    deleted,_ = InventoryDevice.objects.filter(owner=request.user, id=device_id).delete()
    if not deleted:
        raise Http404
    return redirect("inventory")

@require_http_methods(["GET"])
def stylesheet(request):
    return HttpResponse((Path(__file__).resolve().parent/"static"/"account.css").read_bytes(),content_type="text/css; charset=utf-8")


@require_http_methods(["GET"])
def account_script(request):
    return HttpResponse((Path(__file__).resolve().parent/"static"/"account.js").read_bytes(),content_type="application/javascript; charset=utf-8")
