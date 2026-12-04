from django.urls import path
from . import views
base = "tools/flint-remote/account/"
urlpatterns = [
    path(base, views.inventory, name="inventory"),
    path(base+"login/", views.AccountLogin.as_view(), name="login"),
    path(base+"logout/", views.AccountLogout.as_view(), name="logout"),
    path(base+"register/", views.register, name="register"),
    path(base+"devices/<uuid:device_id>/remove/", views.remove_device, name="remove-device"),
    path(base+"account.css", views.stylesheet, name="account-css"),
]
