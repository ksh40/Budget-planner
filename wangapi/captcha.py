import requests
from django.conf import settings

def turnstile_ok(request):
    token = request.POST.get('cf-turnstile-response', '')
    if not token:
        return False
    try:
        r = requests.post(
            'https://challenges.cloudflare.com/turnstile/v0/siteverify',
            data={
                'secret': settings.TURNSTILE_SECRET_KEY,
                'response': token,
                'remoteip': request.META.get('REMOTE_ADDR', ''),
            },
            timeout=5,
        )
        return r.json().get('success', False)
    except (requests.RequestException, ValueError):
        return False