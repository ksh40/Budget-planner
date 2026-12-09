from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.contrib.auth.tokens import default_token_generator
from django.shortcuts import redirect, render
from django.utils.encoding import force_str
from django.utils.http import urlsafe_base64_decode
from django.conf import settings
from django.contrib.auth import login
from django.utils.crypto import constant_time_compare
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from google.auth.transport import requests as google_requests
from google.oauth2 import id_token


from .forms import AddEmailForm, ResetRequestForm, SetPasswordForm
from .services import (
    _notify,
    confirm_verification,
    email_state,
    send_reset_link,
    start_verification,
    google_sign_in,
)


def _report(request, result, email):
    if result == "sent":
        messages.success(request, f"We sent a confirmation link to {email}. It works for 24 hours.")
    elif result == "cooldown":
        messages.error(request, "Please wait a minute before asking for another email.")
    elif result == "already":
        messages.info(request, "That is already your confirmed email.")
    elif result == "taken":
        messages.error(request, "That email is already used by another account.")
    else:
        messages.error(request, "We couldn't send the email just now. Please try again in a bit.")


@login_required(login_url="wangapi_login")
def manage(request):
    info = email_state(request.user)

    # Buttons that need no form: resend the pending link, or confirm the address
    # an Evently account already has.
    action = request.POST.get("action") if request.method == "POST" else None
    if action in ("resend", "confirm_current"):
        target = ""
        if action == "resend":
            target = info["pending"]
        elif info["state"] == "unconfirmed":
            target = info["email"]
        if target:
            _report(request, start_verification(request, request.user, target), target)
        return redirect("emailsetup:manage")

    form = AddEmailForm(request.user, request.POST or None)
    if request.method == "POST" and form.is_valid():
        email = form.cleaned_data["email"]
        _report(request, start_verification(request, request.user, email), email)
        return redirect("emailsetup:manage")

    return render(request, "emailsetup/manage.html", {
        "info": info,
        "form": form,
        "needs_password": "password" in form.fields,
    })


def confirm(request, token):
    """Opened from the email, so it works even if the person isn't logged in."""
    state, target = confirm_verification(token)
    
    return render(request, "emailsetup/confirm.html", {
        "state": state,
        "confirmed_email": target.email if target else "",
    })


def reset_request(request):
    form = ResetRequestForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        send_reset_link(request, form.cleaned_data["identifier"])
        
        return render(request, "emailsetup/reset_request.html", {"form": form, "sent": True})
    return render(request, "emailsetup/reset_request.html", {"form": form, "sent": False})


def _user_from_uid(uidb64):
    User = get_user_model()
    try:
        return User.objects.get(pk=force_str(urlsafe_base64_decode(uidb64)))
    except (TypeError, ValueError, OverflowError, User.DoesNotExist):
        return None


def reset_confirm(request, uidb64, token):
    target = _user_from_uid(uidb64)
    valid = (
        target is not None
        and target.is_active
        and default_token_generator.check_token(target, token)
    )
    if not valid:
        return render(request, "emailsetup/reset_confirm.html", {"invalid": True})

    form = SetPasswordForm(target, request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        _notify(target, "Your password was reset with your email link. If this wasn't you, contact the admin.")
        messages.success(request, "Password changed. Sign in with your new password.")
        return redirect("wangapi_login")
    return render(request, "emailsetup/reset_confirm.html", {"form": form, "invalid": False})

#GOOGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGLE

@csrf_exempt              
@require_POST
def google_login(request):
    cookie = request.COOKIES.get("g_csrf_token", "")
    posted = request.POST.get("g_csrf_token", "")
    if not cookie or not constant_time_compare(cookie, posted):
        messages.error(request, "Google sign-in failed. Please try again.")
        return redirect("wangapi_login")

    credential = request.POST.get("credential", "")
    client_id = getattr(settings, "GOOGLE_CLIENT_ID", "")
    try:
        if not (credential and client_id):
            raise ValueError("missing credential or client id")
        info = id_token.verify_oauth2_token(
            credential, google_requests.Request(), client_id, clock_skew_in_seconds=10
        )
    except ValueError:
        messages.error(request, "Google sign-in failed. Please try again.")
        return redirect("wangapi_login")

    state, user = google_sign_in(info)
    if user is None:
        text = {
            "unverified": "Google didn't confirm that email address, so it is considered unavailable",
            "unconfirmed": ("An account with this email already exists but its email was never confirmed. "
                            "Sign in with your password, confirm your email in Account security, "
                            "then try Google again."),
        }.get(state, "This account can't use Google sign-in. Sign in with your password instead.")
        messages.error(request, text)
        return redirect("wangapi_login")

    login(request, user, backend=settings.AUTHENTICATION_BACKENDS[0])
    return redirect("homeplan")
