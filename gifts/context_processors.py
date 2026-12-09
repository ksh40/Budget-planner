from django.conf import settings


def gifts_flag(request):
    """Lets any template do {% if GIFTS_ENABLED %} (e.g. for the navbar link)."""
    return {"GIFTS_ENABLED": settings.GIFTS_ENABLED}
