# Exact edits to your existing files

Every block below is based on the files you pasted. Do them in order. After each file,
save it. Nothing here changes how your pages look except the new email field and links.

## 0. settings.py: ONE backend (important)

```python
AUTHENTICATION_BACKENDS = [
    "emailsetup.backends.ConfirmedEmailBackend",   # username login + confirmed-email login
]
```
Use only this one entry. If you list ModelBackend as well, Django's `login(request, user)`
(which both of your register views call) raises an error, because it can't pick a backend.
The new backend does everything ModelBackend does.

---

## 1. wangapi/forms.py

**Imports.** Under `from .utils import PLACEHOLDER_SUFFIX` add:
```python
from emailsetup.services import email_taken, is_placeholder_email, normalise_email
```

**RegisterForm.** Add the field under `username = ...`:
```python
    email = forms.EmailField(max_length=254)
```
and add this method right after `clean_username`:
```python
    def clean_email(self):
        email = normalise_email(self.cleaned_data['email'])
        if is_placeholder_email(email):
            raise forms.ValidationError('Enter a real email address.')
        if email_taken(email):
            raise forms.ValidationError('That email is already used by an account. Try signing in to it.')
        return email
```
Leave `save()` alone. The account is still created with the placeholder email, and the real
one is only swapped in when the person clicks the link in their inbox.

---

## 2. wangapi/templates/wangapi/register.html

**a) New email field.** Right after the line
`{% for error in form.username.errors %}<p class="wn-error">{{ error }}</p>{% endfor %}`
add:
```django
        <label for="id_email">Email</label>
        <input type="email" name="email" id="id_email" autocomplete="email" autocapitalize="none"
               maxlength="254" required value="{{ form.email.value|default:'' }}">
        <p class="wn-hint">We'll send a link to confirm it. You can then reset your password by email and sign in with it.</p>
        {% for error in form.email.errors %}<p class="wn-error">{{ error }}</p>{% endfor %}

```

**b) The password hint line.** Replace
`<p class="wn-hint">At least 8 characters. There's no email, so keep in mind.</p>`
with
`<p class="wn-hint">At least 8 characters.</p>`

**c) The hint explanation.** Replace
`<p class="wn-hint">If you forget your password, the hint will grant you access to reset it. Pick something only you know.</p>`
with
`<p class="wn-hint">If you forget your password, you can reset it by email, or with this hint if you can't use your email. Pick something only you know.</p>`

**d) Privacy policy text.** Inside `<div class="wn-policy-body">`, add one more paragraph (also add it to your /privacy page):
```django
                <p>We also store the email address you give us. It is private, never shown to other users, and only used to
                    confirm it is really you and to reset your password.</p>
```

---

## 3. wangapi/views.py

**Imports.** Under `from .models import Bookmark` add:
```python
from emailsetup.forms import EmailOrUsernameLoginForm
from emailsetup.services import start_verification
```

**Login view.** Make it:
```python
class WangapiLoginView(LoginView):
    template_name = 'wangapi/login.html'
    authentication_form = EmailOrUsernameLoginForm
    redirect_authenticated_user = True
```

**register_view.** After `notify_welcome(user, f'Karibu, {user.username}!')` add:
```python
        result = start_verification(request, user, form.cleaned_data['email'])
        if result == 'sent':
            messages.info(request, 'We sent a link to your email. Click it to confirm.')
```
so the block reads:
```python
        user = form.save()
        login(request, user)
        notify_welcome(user, f'Karibu, {user.username}!')
        result = start_verification(request, user, form.cleaned_data['email'])
        if result == 'sent':
            messages.info(request, 'We sent a link to your email. Click it to confirm.')
        return redirect(_safe_next(request))
```
If the email can't be sent, sign-up still works and they can resend from Account security.

**forgot_view.** Replace the `error = (...)` text with:
```python
            error = ("We couldn't find an account with a hint for that username. "
                     "If you confirmed an email, use the 'Email me a reset link instead' link below. "
                     "Otherwise ask the admin to reset your password.")
```

---

## 4. wangapi/templates/wangapi/login.html

Change the error text to:
```django
            <p class="wn-error">That username/email and password don't match. Check both and try again.</p>
```
and the first label to:
```django
        <label for="id_username">Username or email</label>
```
(Only a CONFIRMED email works in that box. Everything else stays the same.)

---

## 5. wangapi/templates/wangapi/forgot.html

Inside `{% if step == 1 %}`, right after its closing `</form>`, add:
```django
        <p class="wn-alt wn-small"><a href="{% url 'emailsetup:reset_request' %}">Email me a reset link instead</a></p>
```
Optionally change that step's lead to:
`<p class="wn-lead">Enter your username. You'll answer your hint to set a new password. Confirmed your email? Use the link below instead.</p>`

---

## 6. wangapi/templates/wangapi/security.html

Right under `{% extends 'plan/base.html' %}` add:
```django
{% load recovery_email %}
```
and right after the `<p class="wn-lead">...</p>` line, before the `<form>`, add:
```django
    {% recovery_email_box %}
```
The box shows Add email / Confirm email / Change email, depending on the account.

---

## 7. Evently: accounts/views.py

**Add near the top:**
```python
import logging
from emailsetup.forms import EmailOrUsernameLoginForm
from emailsetup.services import start_verification

logger = logging.getLogger(__name__)
```

**register_view.** Replace
```python
            from .emails import send_welcome_email
            send_welcome_email(user)
            login(request, user)
```
with
```python
            from .emails import send_welcome_email
            try:
                send_welcome_email(user)
            except Exception:
                logger.exception('Welcome email failed')   # never block sign-up on a mail problem
            start_verification(request, user, user.email)  # sends the confirmation link
            login(request, user)
```

**login_view.** Swap the two `AuthenticationForm` uses for `EmailOrUsernameLoginForm`:
```python
        form = EmailOrUsernameLoginForm(request, data=request.POST)
    ...
        form = EmailOrUsernameLoginForm()
```
and change the label in `accounts/templates/accounts/login.html` to "Username or email".

---

## 8. Add to accounts/models.py and accounts/emails.py

Use `accounts/models_additions.py` (five fields on Profile, then `makemigrations accounts` and `migrate`)
and `accounts/emails_additions.py` (three functions at the bottom of emails.py).
