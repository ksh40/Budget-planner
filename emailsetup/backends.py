from django.contrib.auth import get_user_model
from django.contrib.auth.backends import ModelBackend


class ConfirmedEmailBackend(ModelBackend):
    """
    The ONLY authentication backend you need. It does everything ModelBackend does
    (username + password) and also accepts a CONFIRMED email + password.

    Keep it as the single entry in AUTHENTICATION_BACKENDS: with two backends,
    Django's login(request, user) raises an error unless you pass backend=...,
    and your register views call login() directly.
    """

    def authenticate(self, request, username=None, password=None, **kwargs):
        User = get_user_model()
        if username is None:
            username = kwargs.get(User.USERNAME_FIELD)

        if username and password and "@" in username:
            user = User.objects.filter(
                email__iexact=username.strip(), profile__email_verified=True
            ).first()
            if user is not None and user.check_password(password) and self.user_can_authenticate(user):
                return user

        # Not a confirmed email (or wrong password): normal username login.
        return super().authenticate(request, username=username, password=password, **kwargs)
