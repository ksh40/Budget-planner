import base64, os
from django.http import HttpResponse

class TestGate:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        pw = os.environ.get("CF_TEST_PASSWORD")
        ok = pw and request.headers.get("Authorization") == \
            "Basic " + base64.b64encode(f"uko:{pw}".encode()).decode()
        if not ok:
            r = HttpResponse("Private", status=401)
            r["WWW-Authenticate"] = 'Basic realm="test"'
        else:
            r = self.get_response(request)
        r["X-Robots-Tag"] = "noindex"
        return r

class HyperdriveSetup:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        from workers import env
        from django.db import connections
        hd = env.HYPERDRIVE
        connections.databases["default"].update({
            "HOST": hd.host, "PORT": int(hd.port), "NAME": hd.database,
            "USER": hd.user, "PASSWORD": hd.password,
        })
        return self.get_response(request)
