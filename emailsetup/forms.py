from django import forms
from django.contrib.auth.forms import AuthenticationForm, SetPasswordForm  # noqa: F401
from django.core.validators import MaxLengthValidator

from .services import email_taken, is_placeholder_email, normalise_email


class AddEmailForm(forms.Form):
    email = forms.EmailField(
        max_length=254,
        label="Email",
        widget=forms.EmailInput(attrs={"autocomplete": "email", "placeholder": "you@example.com"}),
    )
    password = forms.CharField(
        label="Current password",
        required=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "current-password"}),
    )

    def __init__(self, user, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user
        if user.has_usable_password():
            self.fields["password"].required = True
        else:
            del self.fields["password"]      # e.g. accounts that only use Google

    def clean_email(self):
        email = normalise_email(self.cleaned_data["email"])
        if is_placeholder_email(email):
            raise forms.ValidationError("Enter a real email address.")
        if email_taken(email, exclude_user=self.user):
            raise forms.ValidationError("That email is already used by another account.")
        return email

    def clean_password(self):
        password = self.cleaned_data.get("password")
        if not self.user.check_password(password):
            raise forms.ValidationError("That password isn't right.")
        return password


class ResetRequestForm(forms.Form):
    identifier = forms.CharField(
        max_length=254,
        label="Username or email",
        widget=forms.TextInput(attrs={"autocomplete": "username", "autofocus": True}),
    )


class EmailOrUsernameLoginForm(AuthenticationForm):
    """
    The normal login form, but the first box also accepts a confirmed email.
    (Django limits that box to the username length, 50 here, which would reject
    long email addresses.)
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        field = self.fields["username"]
        field.max_length = 254
        field.validators = [v for v in field.validators if not isinstance(v, MaxLengthValidator)]
        field.validators.append(MaxLengthValidator(254))
        field.widget.attrs["maxlength"] = 254
