from django.urls import path
from . import views, status_views
base = "tools/flint-remote/account/"
urlpatterns = [
    path(base, views.inventory, name="inventory"),
    path(base+"login/", views.AccountLogin.as_view(), name="login"),
    path(base+"logout/", views.AccountLogout.as_view(), name="logout"),
    path(base+"register/", views.register, name="register"),
    path(base+"devices/<uuid:device_id>/remove/", views.remove_device, name="remove-device"),
    path(base+"status/invite/", status_views.issue_status_invite, name="status-invite"),
    path(base+"status/<uuid:device_id>/revoke/", status_views.revoke_status, name="status-revoke"),
    path(base+"api/status/register/", status_views.register_status, name="status-register"),
    path(base+"api/status/heartbeat/", status_views.heartbeat, name="status-heartbeat"),
    path(base+"api/status/disconnect/", status_views.disconnect, name="status-disconnect"),
    path(base+"account.css", views.stylesheet, name="account-css"),
    path(base+"account.js", views.account_script, name="account-js"),
]
