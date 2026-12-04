import ipaddress
from django.conf import settings

def client_ip(request):
    remote = request.META.get("REMOTE_ADDR", "")
    # Production app only accepts connections from the loopback web proxy.
    # The proxy must overwrite X-Real-IP. Do not trust caller-supplied values
    # when the peer is not the local proxy.
    if not settings.DEVELOPMENT and remote in ("127.0.0.1", "::1"):
        remote = request.META.get("HTTP_X_REAL_IP", remote)
    try:
        return str(ipaddress.ip_address(remote))
    except ValueError:
        return None


class AccountHeaders:
    def __init__(self, get_response):
        self.get_response = get_response
    def __call__(self, request):
        response = self.get_response(request)
        response["Cache-Control"] = "no-store"
        response["Content-Security-Policy"] = "default-src 'none'; script-src 'self'; style-src 'self'; form-action 'self'; base-uri 'none'; frame-ancestors 'none'"
        response["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
        return response
