from django.conf import settings
from django.contrib.auth import authenticate, get_user_model
from django.core import mail
from django.test import RequestFactory, TestCase, override_settings
from django.urls import reverse

from accounts.models import Profile
from wangapi.utils import PLACEHOLDER_SUFFIX

from . import services
from .forms import AddEmailForm, EmailOrUsernameLoginForm

User = get_user_model()

TEST_STORAGES = {
    **settings.STORAGES,
    "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
}

BASE = dict(
    SITE_URL="https://example.test",
    DEFAULT_FROM_EMAIL="UkoNaNgapi <noreply@example.test>",
    AUTHENTICATION_BACKENDS=["emailsetup.backends.ConfirmedEmailBackend"],
    STORAGES=TEST_STORAGES,
)

PASSWORD = "Pass-12345-xyz"


def make_evently_user(username="evi", email="evi@example.com", **extra):
    """An Evently-style account: has a real email, nobody has confirmed it."""
    return User.objects.create_user(email, PASSWORD, username=username, **extra)


def make_wangapi_user(username="wanji"):
    """A wangapi-style account: only a made-up placeholder email."""
    return User.objects.create_user(f"{username}{PLACEHOLDER_SUFFIX}", PASSWORD, username=username)


def link_in(message):
    """The first line of the email body that starts with our site address."""
    for line in message.body.splitlines():
        line = line.strip()
        if line.startswith("https://example.test"):
            return line
    raise AssertionError("no link found in email")


def path_of(link):
    return link.replace("https://example.test", "")


def token_of(link):
    return link.rstrip("/").split("/")[-1]


@override_settings(**BASE)
class EmailTests(TestCase):
    def setUp(self):
        self.wangapi = make_wangapi_user()
        self.evently = make_evently_user()
        self.request = RequestFactory().get("/")

    def start(self, user, email):
        Profile.objects.filter(user=user).update(last_verification_sent_at=None)
        return services.start_verification(self.request, user, email)

    def confirm(self, user, email):
        self.start(user, email)
        state, _ = services.confirm_verification(token_of(link_in(mail.outbox[-1])))
        user.refresh_from_db()
        return state


    def test_wangapi_account_starts_with_no_email(self):
        self.assertEqual(services.email_state(self.wangapi)["state"], "none")

    def test_evently_account_starts_unconfirmed(self):
        info = services.email_state(self.evently)
        self.assertEqual(info["state"], "unconfirmed")
        self.assertEqual(info["email"], "evi@example.com")

    # ---- confirming ----

    def test_start_sends_a_link_and_changes_nothing_until_it_is_clicked(self):
        self.assertEqual(self.start(self.wangapi, "New@Example.com"), "sent")
        self.wangapi.refresh_from_db()
        self.assertTrue(self.wangapi.email.endswith(PLACEHOLDER_SUFFIX))
        profile = Profile.objects.get(user=self.wangapi)
        self.assertEqual(profile.pending_email, "new@example.com")
        self.assertFalse(profile.email_verified)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ["new@example.com"])
        self.assertEqual(services.email_state(self.wangapi)["state"], "pending")

    def test_clicking_the_link_sets_and_confirms_the_email(self):
        self.start(self.wangapi, "new@example.com")
        response = self.client.get(path_of(link_in(mail.outbox[0])))
        self.assertEqual(response.status_code, 200)
        self.wangapi.refresh_from_db()
        profile = Profile.objects.get(user=self.wangapi)
        self.assertEqual(self.wangapi.email, "new@example.com")
        self.assertTrue(profile.email_verified)
        self.assertEqual(profile.pending_email, "")
        self.assertEqual(services.email_state(self.wangapi)["state"], "verified")

    def test_second_request_within_a_minute_is_blocked(self):
        services.start_verification(self.request, self.wangapi, "new@example.com")
        result = services.start_verification(self.request, self.wangapi, "new@example.com")
        self.assertEqual(result, "cooldown")
        self.assertEqual(len(mail.outbox), 1)

    def test_evently_account_confirms_the_address_it_already_has(self):
        self.assertEqual(self.confirm(self.evently, self.evently.email), "confirmed")
        self.assertEqual(self.evently.email, "evi@example.com")
        self.assertTrue(Profile.objects.get(user=self.evently).email_verified)
        self.assertEqual(len(mail.outbox), 1)      # just the link, no "changed" notice

    def test_an_address_used_by_another_account_is_refused(self):
        self.assertEqual(self.start(self.wangapi, "EVI@example.com"), "taken")
        self.assertEqual(len(mail.outbox), 0)

    def test_an_older_link_stops_working_after_a_new_one_is_sent(self):
        self.start(self.wangapi, "one@example.com")
        old_token = token_of(link_in(mail.outbox[-1]))
        self.start(self.wangapi, "two@example.com")
        state, _ = services.confirm_verification(old_token)
        self.assertEqual(state, "invalid")

    def test_tampered_link_is_invalid(self):
        state, _ = services.confirm_verification("not-a-real-token")
        self.assertEqual(state, "invalid")

    def test_changing_the_email_notifies_the_old_address(self):
        self.confirm(self.evently, self.evently.email)
        mail.outbox.clear()
        self.assertEqual(self.confirm(self.evently, "fresh@example.com"), "confirmed")
        recipients = [m.to[0] for m in mail.outbox]
        self.assertIn("evi@example.com", recipients)
        self.assertEqual(self.evently.email, "fresh@example.com")

    # ---- the form ----

    def test_form_needs_the_current_password(self):
        bad = AddEmailForm(self.wangapi, {"email": "a@example.com", "password": "wrong"})
        self.assertFalse(bad.is_valid())
        good = AddEmailForm(self.wangapi, {"email": "a@example.com", "password": PASSWORD})
        self.assertTrue(good.is_valid())

    def test_form_rejects_an_address_used_elsewhere(self):
        form = AddEmailForm(self.wangapi, {"email": "EVI@example.com", "password": PASSWORD})
        self.assertFalse(form.is_valid())
        self.assertIn("email", form.errors)

    # ---- signing in with the email ----

    def test_sign_in_with_confirmed_email(self):
        self.confirm(self.evently, self.evently.email)
        found = authenticate(None, username="EVI@example.com", password=PASSWORD)
        self.assertEqual(found, self.evently)

    def test_unconfirmed_email_cannot_sign_in(self):
        self.assertIsNone(authenticate(None, username="evi@example.com", password=PASSWORD))

    def test_wrong_password_and_username_login(self):
        self.confirm(self.evently, self.evently.email)
        self.assertIsNone(authenticate(None, username="evi@example.com", password="nope"))
        self.assertEqual(authenticate(None, username="evi", password=PASSWORD), self.evently)

    def test_client_login_with_confirmed_email(self):
        self.confirm(self.evently, self.evently.email)
        self.assertTrue(self.client.login(username="evi@example.com", password=PASSWORD))

    def test_login_form_accepts_a_long_email(self):
        long_email = "a" * 60 + "@example.com"
        field = EmailOrUsernameLoginForm(None).fields["username"]
        self.assertEqual(field.clean(long_email), long_email)

    def test_placeholder_style_address_is_refused(self):
        form = AddEmailForm(self.evently, {"email": "x" + PLACEHOLDER_SUFFIX, "password": PASSWORD})
        self.assertFalse(form.is_valid())
        self.assertIn("email", form.errors)

    # ---- resetting the password by email ----

    def test_unknown_account_gets_no_email_but_the_same_page(self):
        response = self.client.post(reverse("emailsetup:reset_request"),
                                    {"identifier": "nobody@example.com"})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "If that account has a confirmed email")
        self.assertEqual(len(mail.outbox), 0)

    def test_unconfirmed_email_gets_no_reset_link(self):
        services.send_reset_link(self.request, "evi")
        services.send_reset_link(self.request, "evi@example.com")
        self.assertEqual(len(mail.outbox), 0)

    def test_reset_by_username_and_by_email(self):
        self.confirm(self.evently, self.evently.email)
        mail.outbox.clear()
        services.send_reset_link(self.request, "evi")
        self.assertEqual(len(mail.outbox), 1)
        Profile.objects.filter(user=self.evently).update(last_reset_sent_at=None)
        services.send_reset_link(self.request, "EVI@example.com")
        self.assertEqual(len(mail.outbox), 2)

    def test_reset_is_rate_limited(self):
        self.confirm(self.evently, self.evently.email)
        mail.outbox.clear()
        services.send_reset_link(self.request, "evi")
        services.send_reset_link(self.request, "evi")
        self.assertEqual(len(mail.outbox), 1)

    def test_staff_accounts_are_not_reset_by_email(self):
        boss = make_evently_user("boss", "boss@example.com", is_staff=True)
        self.confirm(boss, boss.email)
        mail.outbox.clear()
        services.send_reset_link(self.request, "boss")
        self.assertEqual(len(mail.outbox), 0)

    def test_full_reset_flow_changes_the_password(self):
        self.confirm(self.evently, self.evently.email)
        mail.outbox.clear()
        services.send_reset_link(self.request, "evi")
        path = path_of(link_in(mail.outbox[-1]))

        self.assertEqual(self.client.get(path).status_code, 200)
        response = self.client.post(path, {
            "new_password1": "Brand-new-pass-789",
            "new_password2": "Brand-new-pass-789",
        })
        self.assertEqual(response.status_code, 302)
        self.evently.refresh_from_db()
        self.assertTrue(self.evently.check_password("Brand-new-pass-789"))


        self.assertContains(self.client.get(path), "invalid or has expired")


#GOOGLEEEEEEEEEEEEEEEEEEEEEEEEEEEEEEEEEEEEEEEEEEEEEEEEEEEEEEEEEEEEE
@override_settings(**BASE)
class GoogleSignInTests(TestCase):
    def info(self, **over):
        data = {"sub": "g-123", "email": "new@example.com", "email_verified": True}
        data.update(over)
        return data

    def test_new_google_user_is_created_and_confirmed(self):
        state, user = services.google_sign_in(self.info())
        self.assertEqual(state, "new")
        profile = Profile.objects.get(user=user)
        self.assertTrue(profile.email_verified)
        self.assertEqual(profile.google_sub, "g-123")
        self.assertFalse(user.has_usable_password())
        self.assertEqual(user.email, "new@example.com")

    def test_second_sign_in_finds_the_same_account(self):
        _, first = services.google_sign_in(self.info())
        state, again = services.google_sign_in(self.info(email="changed@example.com"))
        self.assertEqual((state, again), ("ok", first))

    def test_links_to_an_account_with_a_confirmed_email(self):
        user = make_evently_user("evi", "evi@example.com")
        Profile.objects.filter(user=user).update(email_verified=True)
        state, found = services.google_sign_in(self.info(email="EVI@example.com"))
        self.assertEqual((state, found), ("ok", user))
        self.assertEqual(Profile.objects.get(user=user).google_sub, "g-123")

    def test_unconfirmed_email_is_not_linked(self):
        make_evently_user("evi", "evi@example.com")
        state, user = services.google_sign_in(self.info(email="evi@example.com"))
        self.assertEqual((state, user), ("unconfirmed", None))

    def test_staff_cannot_use_google(self):
        boss = make_evently_user("boss", "boss@example.com", is_staff=True)
        Profile.objects.filter(user=boss).update(email_verified=True)
        self.assertEqual(services.google_sign_in(self.info(email="boss@example.com"))[0], "blocked")

    def test_google_must_vouch_for_the_email(self):
        self.assertEqual(services.google_sign_in(self.info(email_verified=False))[0], "unverified")
