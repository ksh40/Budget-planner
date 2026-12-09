from django import template

from emailsetup.services import email_state
from django.conf import settings
from django.urls import reverse

register = template.Library()


@register.inclusion_tag("emailsetup/_section.html", takes_context=True)
def recovery_email_box(context):
    """Drop {% recovery_email_box %} into the Account security page."""
    request = context.get("request")
    user = getattr(request, "user", None)
    info = email_state(user) if user is not None and user.is_authenticated else None
    return {"info": info}

@register.inclusion_tag("emailsetup/_google_button.html", takes_context=True)
def google_button(context):
    request = context.get("request")
    client_id = getattr(settings, "GOOGLE_CLIENT_ID", "")
    login_uri = ""
    if client_id and request is not None:
        login_uri = request.build_absolute_uri(reverse("emailsetup:google_login"))
        if not settings.DEBUG:
            login_uri = login_uri.replace("http://", "https://", 1)
    return {"client_id": client_id, "login_uri": login_uri}