from django.urls import path
from . import views, status_views, controller_views, probe_views, workspace_views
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
    path(base+"controller/", controller_views.controller_page, name="controller-page"),
    path(base+"controller/issue/", controller_views.issue_controller, name="controller-issue"),
    path(base+"controller/<uuid:grant_id>/revoke/", controller_views.revoke_controller, name="controller-revoke"),
    path(base+"api/controller/devices/", controller_views.controller_devices, name="controller-devices"),
    path(base+"api/controller/probe/<uuid:device_id>/", probe_views.start_probe, name="probe-start"),
    path(base+"api/controller/probe/result/<uuid:probe_id>/", probe_views.probe_result, name="probe-result"),
    path(base+"api/status/probe/", probe_views.poll_probe, name="probe-poll"),
    path(base+"api/status/probe/<uuid:probe_id>/reply/", probe_views.reply_probe, name="probe-reply"),
    path(base+"api/controller/workspace/<uuid:device_id>/", workspace_views.request_listing, name="workspace-request"),
    path(base+"api/controller/workspace/result/<uuid:listing_id>/", workspace_views.listing_result, name="workspace-result"),
    path(base+"api/status/workspace/", workspace_views.poll_listing, name="workspace-poll"),
    path(base+"api/status/workspace/<uuid:listing_id>/reply/", workspace_views.reply_listing, name="workspace-reply"),
    path(base+"account.css", views.stylesheet, name="account-css"),
    path(base+"account.js", views.account_script, name="account-js"),
]
