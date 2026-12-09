# Email for accounts: setup guide (built on Evently's User + Profile + emails.py)

What changes for people:
- Evently sign-up already asks for an email. It now also gets a confirmation link.
- wangapi sign-up asks for an email too (confirmed with a link).
- Existing users get an "Email" section in Account security: Add email (wangapi accounts),
  or Confirm email (Evently accounts whose email nobody has confirmed yet).
- A CONFIRMED email lets people reset their password by email and sign in with it
  (on both the Evently and the wangapi login pages).
- The hint stays as the fallback.

Where the data lives (nothing new is created):
- the address: `User.email` (already unique)
- confirmed? / pending address / cooldowns: five new fields on `accounts.Profile`
- sending: three new functions in `accounts/emails.py`, same style as the others
- the app `emailsetup/` holds the pages, links and login-by-email. It has NO database tables.

---

## Part 1: Brevo (sends the emails)

The emails go out through Brevo's web API (HTTPS), not SMTP, so it works on Vercel,
Render and anywhere you move to later.

1. Create a free account at brevo.com (free plan: 300 emails a day). New accounts may be
   reviewed before sending is switched on. If sending fails with an "account not
   activated" type message, contact Brevo support.
2. Menu top-right > SMTP & API > API Keys tab > generate a new API key.
   Use the API key (v3). Do NOT use the SMTP key.
3. Keep it secret: environment variables only, never in code or GitHub.

## Part 2: Send from your own domain (Cloudflare DNS)

1. Brevo: Settings > Senders, Domains & Dedicated IPs > Domains > Add a domain >
   `ukonangapi.lol` > "Authenticate the domain yourself".
2. Brevo shows three kinds of DNS records: a Brevo code (TXT on `@`), DKIM (TXT or CNAME)
   and DMARC (TXT on `_dmarc`).
3. Cloudflare: your domain > DNS > Records > Add record, one per Brevo record, exactly as shown.
   - CNAME records must be **DNS only** (grey cloud).
   - A domain can have only ONE DMARC record. If you already have one, edit it instead.
   - Keep a single SPF record on the domain if you have one.
4. Back in Brevo click "Authenticate this email domain" (minutes up to 48 hours).
5. Brevo: Senders > add `noreply@ukonangapi.lol`.

For quick tests before DNS is ready you can use a sender address you verified in Brevo.
Don't use a gmail.com sender for real users: it usually fails the spam checks.

## Part 3: settings.py and urls.py

```
pip install django-anymail requests
```
(add both to requirements.txt)

Replace your old Gmail block (EMAIL_BACKEND ... EMAIL_HOST_PASSWORD and
`DEFAULT_FROM_EMAIL = config('EMAIL_HOST_USER')`) with:

```python
# ---- Email: sent through Brevo's web API ----
BREVO_API_KEY = config("BREVO_API_KEY", default="")
if BREVO_API_KEY:
    EMAIL_BACKEND = "anymail.backends.brevo.EmailBackend"
    ANYMAIL = {"BREVO_API_KEY": BREVO_API_KEY}
else:
    # No key (local work): emails are printed in the terminal instead of sent.
    EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"

DEFAULT_FROM_EMAIL = config("DEFAULT_FROM_EMAIL", default="UkoNaNgapi <noreply@ukonangapi.lol>")
SERVER_EMAIL = DEFAULT_FROM_EMAIL
SITE_URL = config("SITE_URL", default="http://127.0.0.1:8000")   # no trailing slash
PASSWORD_RESET_TIMEOUT = 60 * 60    # reset links last 1 hour (Django's default is 3 days)

AUTHENTICATION_BACKENDS = [
    "emailsetup.backends.ConfirmedEmailBackend",   # username login + confirmed-email login
]
```
Use only this one entry. With two backends Django's `login(request, user)`, which both of
your register views call, raises an error.
Add `'emailsetup',` to INSTALLED_APPS.

Root urls.py, BEFORE `path('', include('plan.urls'))`:
```python
path('email/', include('emailsetup.urls')),
```

IMPORTANT side effect: every email your site already sends (Evently welcome, organiser
verification, event approved/rejected, flag and admin notices) goes through Brevo too,
from `noreply@ukonangapi.lol`. Check those still look right after the switch.

## Part 4: The Evently pieces

### a) accounts/models.py: five fields on Profile
Copy the lines in `accounts/models_additions.py` into `class Profile`, then:
```
python manage.py makemigrations accounts
python manage.py migrate
```
Your settings point at the Neon database. Check whether that is your live database before migrating.
The migration only adds columns with defaults, so it's safe for existing rows.

### b) accounts/emails.py: three functions
Paste the functions from `accounts/emails_additions.py` at the bottom of the file.

### c) Copy the `emailsetup/` folder next to your other apps.

### d) Edits to your existing pages and views
Everything else (Evently register and login, wangapi forms, register.html, login.html,
forgot.html, security.html, wangapi/views.py) is in **EXACT_EDITS.md**, written against the
files you pasted. Do them in that order.

### e) The "One last step" popup in base.html
```django
{% if user.is_authenticated and not user.profile.has_hint and not user.profile.email_verified and request.resolver_match.url_name != 'wangapi_security' and request.resolver_match.app_name != 'emailsetup' %}
<div id="hint-popup" class="signup-popup-overlay" hidden>
    <div class="signup-popup" role="dialog" aria-modal="true" aria-labelledby="hint-title">
        <h2 id="hint-title">Secure your account</h2>
        <p>Confirm your email or add a hint. If you ever forget your password, that's how you get back in.</p>
        <a href="{% url 'emailsetup:manage' %}" class="signup-popup-button">Confirm / add email</a>
        <a href="{% url 'wangapi_security' %}" class="signup-popup-button">Add a hint</a>
        <button type="button" class="signup-popup-skip" id="hint-later">Remind me later</button>
    </div>
</div>
{# keep your existing <script> for hint-popup exactly as it is #}
{% endif %}
```

## Part 5: Test on your computer

With no BREVO_API_KEY set, emails print in the terminal, so you don't need Brevo yet.

1. `python manage.py test emailsetup`
2. `python manage.py runserver`
3. Register a new Evently account. The terminal prints the confirmation email. Open the link.
4. Register a new wangapi account with an email. Confirm it. Log out and sign in with the email + password.
5. Go to `/email/reset/`, enter a username, copy the reset link from the terminal, set a new password.
6. Log in as an old account, open Account security, and use the Email section.

Then set BREVO_API_KEY in your .env to test a real send to your own inbox.

## Part 6: Go live on Vercel

1. Vercel > your project > Settings > Environment Variables:
   - `BREVO_API_KEY` = your Brevo API key
   - `DEFAULT_FROM_EMAIL` = `UkoNaNgapi <noreply@ukonangapi.lol>`
   - `SITE_URL` = `https://www.ukonangapi.lol`
2. Redeploy.
3. Send yourself a confirmation from the live site. In Gmail use "Show original" and check
   SPF, DKIM and DMARC all say PASS.
4. Add a line to your privacy page: you store an email for confirming identity and password resets.

## Things to know

- **Existing Evently emails are not trusted yet.** They were never confirmed, so they can't
  be used to reset a password or sign in until each person confirms theirs.
- **`User.email` is unique.** An address held by one account (even unconfirmed) can't be
  confirmed by another. The message tells them to sign in to that account. If someone
  squats on an address, you can fix it in the admin.
- **Your analytics page counts wangapi accounts by the placeholder suffix.** Once a wangapi
  user confirms a real email they stop matching, so that count will drift down.
- **Staff and superusers** can't be reset by email (use the admin).
- **Not included yet:** Turnstile on the register and reset forms, and Google sign-in.
  A confirmed email is what Google sign-in will later match on.
