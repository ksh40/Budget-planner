import logging
from datetime import timedelta
import re

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.tokens import default_token_generator
from django.core import signing
from django.db import IntegrityError, transaction
from django.urls import reverse
from django.utils import timezone
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode

from accounts import emails as mailer
from accounts.models import Profile

logger = logging.getLogger(__name__)
User = get_user_model()

VERIFY_SALT = "emailsetup.verify"
VERIFY_MAX_AGE = 60 * 60 * 24          
COOLDOWN = timedelta(seconds=60)       



def normalise_email(value):
    return (value or "").strip().lower()


def mask_email(email):
    local, _, domain = (email or "").partition("@")
    return f"{local[:1]}***@{domain}" if domain else ""


def get_profile(user):
    profile, _ = Profile.objects.get_or_create(user=user)
    return profile


def is_placeholder_email(email):
    
    from wangapi.utils import PLACEHOLDER_SUFFIX
    return (email or "").strip().lower().endswith(PLACEHOLDER_SUFFIX.lower())


def has_real_email(user):
    email = user.email or ""
    return bool(email) and not is_placeholder_email(email)


def email_taken(email, exclude_user=None):
    
    qs = User.objects.filter(email__iexact=email)
    if exclude_user is not None:
        qs = qs.exclude(pk=exclude_user.pk)
    return qs.exists()


def email_state(user):
    
    profile = get_profile(user)
    real = has_real_email(user)
    if profile.email_verified and real:
        state = "verified"
    elif profile.pending_email:
        state = "pending"
    elif real:
        state = "unconfirmed"
    else:
        state = "none"
    return {"state": state, "email": user.email if real else "", "pending": profile.pending_email}


def cooldown_left(sent_at):
    if not sent_at:
        return 0
    left = COOLDOWN - (timezone.now() - sent_at)
    return max(0, int(left.total_seconds()))


def _site_root(request=None):
    base = (getattr(settings, "SITE_URL", "") or "").rstrip("/")
    if base:
        return base
    if request is not None:
        return request.build_absolute_uri("/").rstrip("/")
    return ""


def _notify(user, text):
    """In-app notification; never lets a notification problem break the flow."""
    try:
        from notifications.services import notify
        notify(user, text)
    except Exception:
        logger.exception("Could not create notification")


def _safely(send, *args):
    try:
        send(*args)
    except Exception:
        logger.exception("Could not send email (%s)", getattr(send, "__name__", "?"))
        return False
    return True


# ---------- confirming an email ----------

def start_verification(request, user, email):
    """
    Remember `email` as pending and mail the confirmation link to it.
    Returns one of: "sent", "failed", "cooldown", "already", "taken".
    For an Evently account's existing address, pass user.email.
    """
    email = normalise_email(email)
    profile = get_profile(user)

    if profile.email_verified and (user.email or "").lower() == email:
        return "already"
    if email_taken(email, exclude_user=user):
        return "taken"
    if cooldown_left(profile.last_verification_sent_at):
        return "cooldown"

    profile.pending_email = email
    profile.last_verification_sent_at = timezone.now()
    profile.save(update_fields=["pending_email", "last_verification_sent_at"])

    token = signing.dumps({"uid": user.pk, "email": email}, salt=VERIFY_SALT)
    link = _site_root(request) + reverse("emailsetup:confirm", args=[token])
    return "sent" if _safely(mailer.send_email_confirmation, user, email, link) else "failed"


def confirm_verification(token):

    try:
        data = signing.loads(token, salt=VERIFY_SALT, max_age=VERIFY_MAX_AGE)
        uid, email = data["uid"], normalise_email(data["email"])
    except (signing.BadSignature, KeyError, TypeError):
        return "invalid", None

    user = User.objects.filter(pk=uid).first()
    if user is None:
        return "invalid", None
    profile = get_profile(user)

    if profile.email_verified and (user.email or "").lower() == email:
        return "already", user
    if (profile.pending_email or "").lower() != email:
        return "invalid", user           # an older link that was replaced
    if email_taken(email, exclude_user=user):
        return "taken", user

    old_email = user.email if has_real_email(user) else ""
    user.email = email
    profile.email_verified = True
    profile.email_verified_at = timezone.now()
    profile.pending_email = ""
    try:
        with transaction.atomic():
            user.save(update_fields=["email"])
            profile.save(update_fields=["email_verified", "email_verified_at", "pending_email"])
    except IntegrityError:
        return "taken", user

    if old_email and old_email.lower() != email:
        _safely(mailer.send_email_changed_notice, user, old_email, mask_email(email))
    _notify(user, "Your email is confirmed. You can now reset your password by email.")
    return "confirmed", user


# ---------- password reset by email ----------

def send_reset_link(request, identifier):

    identifier = (identifier or "").strip()
    if not identifier:
        return

    if "@" in identifier:
        user = User.objects.filter(email__iexact=identifier).first()
    else:
        user = User.objects.filter(username__iexact=identifier).first()
    if user is None or not user.is_active:
        return
    # Staff and superusers are recovered by the admin, not by email.
    if user.is_staff or user.is_superuser:
        return

    profile = get_profile(user)
    if not (profile.email_verified and has_real_email(user)):
        return
    if cooldown_left(profile.last_reset_sent_at):
        return

    profile.last_reset_sent_at = timezone.now()
    profile.save(update_fields=["last_reset_sent_at"])

    uid = urlsafe_base64_encode(force_bytes(user.pk))
    token = default_token_generator.make_token(user)
    link = _site_root(request) + reverse("emailsetup:reset_confirm", args=[uid, token])
    _safely(mailer.send_password_reset_email, user, user.email, link)

def _unique_username(base):
    base = re.sub(r"[^A-Za-z0-9_.]", "", base)[:24]
    if len(base) < 3:
        base = f"{base}user"[:24]
    name, n = base, 1
    while User.objects.filter(username__iexact=name).exists():
        n += 1
        name = f"{base}{n}"
    return name

#GOOGLE SIGN UPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPP
def google_sign_in(info):

    sub = str(info.get("sub") or "")
    email = normalise_email(info.get("email"))
    if not sub or not email or info.get("email_verified") not in (True, "true"):
        return "unverified", None

    state = "ok"
    profile = Profile.objects.select_related("user").filter(google_sub=sub).first()

    if profile is None:
        existing = User.objects.filter(email__iexact=email).first()
        if existing is not None:
            profile = get_profile(existing)
            if not (profile.email_verified and has_real_email(existing)):
                return "unconfirmed", None
            if profile.google_sub:                
                return "blocked", None
            profile.google_sub = sub
            profile.save(update_fields=["google_sub"])
        else:
            try:
                with transaction.atomic():
                    user = User(
                        username=_unique_username(email.split("@")[0]),
                        email=email,
                        role="attendee",
                    )
                    user.set_unusable_password()
                    user.save()
                    profile = get_profile(user)
                    profile.email_verified = True
                    profile.email_verified_at = timezone.now()
                    profile.google_sub = sub
                    profile.save(update_fields=["email_verified", "email_verified_at", "google_sub"])
            except IntegrityError:
                return "blocked", None
            _notify(user, f"Karibu, {user.username}!")
            state = "new"

    user = profile.user
    if not user.is_active or user.is_staff or user.is_superuser:
        return "blocked", None
    return state, user