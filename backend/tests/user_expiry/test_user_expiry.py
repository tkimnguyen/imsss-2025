from datetime import timedelta
from imsss_2025.user_expiry import FIELD
from imsss_2025.user_expiry import PLUGIN_ID
from imsss_2025.user_expiry import site_today
from plone import api
from plone.app.testing import setRoles
from plone.app.testing import SITE_OWNER_NAME
from plone.app.testing import SITE_OWNER_PASSWORD
from plone.app.testing import TEST_USER_ID
from plone.restapi.testing import RelativeSession
from Products.CMFPlone.tests.utils import MockMailHost
from Products.MailHost.interfaces import IMailHost
from zope.component import getSiteManager

import email
import email.header
import pytest
import transaction


PASSWORD = "secret-password-123"  # noqa: S105
USERS = {
    "boss": ("Manager", "boss@example.org", "The Boss"),
    "siteadmin": ("Site Administrator", "siteadmin@example.org", "Site Admin"),
    "editor": ("Editor", "editor@example.org", "An Editor"),
    "eliza": ("Member", "eliza@example.org", "Eliza Member"),
}


def days(n):
    return (site_today() + timedelta(days=n)).isoformat()


@pytest.fixture
def portal(functional):
    portal = functional["portal"]
    setRoles(portal, TEST_USER_ID, ["Manager"])
    for user_id, (role, mail, fullname) in USERS.items():
        api.user.create(
            username=user_id,
            email=mail,
            password=PASSWORD,
            roles=[role],
            properties={"fullname": fullname},
        )
    portal._original_MailHost = portal.MailHost
    mailhost = MockMailHost("MailHost")
    portal.MailHost = mailhost
    getSiteManager(portal).registerUtility(mailhost, provided=IMailHost)
    api.portal.set_registry_record("plone.email_from_address", "site@example.org")
    api.portal.set_registry_record("plone.email_from_name", "IMSSS")
    transaction.commit()
    yield portal
    portal.MailHost = portal._original_MailHost
    getSiteManager(portal).registerUtility(portal.MailHost, provided=IMailHost)
    transaction.commit()


@pytest.fixture
def plugin(portal):
    return portal.acl_users[PLUGIN_ID]


def session(portal, user_id=None, password=PASSWORD):
    s = RelativeSession(portal.absolute_url())
    s.headers.update({"Accept": "application/json"})
    if user_id:
        s.auth = (user_id, password)
    return s


@pytest.fixture
def boss(portal):
    s = session(portal, "boss")
    yield s
    s.close()


def set_expiry(boss, user_id, value):
    response = boss.patch(f"@users/{user_id}", json={FIELD: value})
    assert response.status_code == 204, response.text
    transaction.begin()


def login(portal, user_id):
    with session(portal) as s:
        return s.post("@login", json={"login": user_id, "password": PASSWORD})


class TestSetup:
    def test_plugin_comes_first(self, portal):
        from imsss_2025.user_expiry.setup import INTERFACES

        plugins = portal.acl_users.plugins
        for iface in INTERFACES:
            assert plugins.listPluginIds(iface)[0] == PLUGIN_ID

    def test_install_is_repeatable(self, portal):
        from imsss_2025.user_expiry.setup import install

        install()
        install()
        from plone.app.users.browser.schemaeditor import serialize_ttw_schema

        schema = serialize_ttw_schema()
        assert schema.count(f'name="{FIELD}"') == 1
        assert 'name="home_page"' in schema

    def test_managers_see_the_field(self, boss):
        schema = boss.get("@userschema").json()
        assert FIELD in schema["properties"]
        assert schema["properties"][FIELD]["widget"] == "date"

    def test_site_admins_see_the_field(self, portal):
        with session(portal, "siteadmin") as s:
            assert FIELD in s.get("@userschema").json()["properties"]

    def test_users_dont_see_the_field(self, portal):
        with session(portal, "eliza") as s:
            schema = s.get("@userschema").json()
        assert FIELD not in schema["properties"]
        assert "fullname" in schema["properties"]


class TestSettingTheDate:
    def test_manager_sets_and_sees_it(self, portal, boss, plugin):
        set_expiry(boss, "eliza", days(30))
        assert plugin.get_expiry("eliza") == days(30)
        user = boss.get("@users/eliza").json()
        assert user[FIELD] == days(30)
        listed = {u["id"]: u for u in boss.get("@users").json()}
        assert listed["eliza"][FIELD] == days(30)
        assert listed["editor"][FIELD] in ("", None)

    def test_site_admin_can_set_it(self, portal, plugin):
        with session(portal, "siteadmin") as s:
            response = s.patch("@users/eliza", json={FIELD: days(5)})
        assert response.status_code == 204
        transaction.begin()
        assert plugin.get_expiry("eliza") == days(5)

    def test_clearing_it(self, portal, boss, plugin):
        set_expiry(boss, "eliza", days(30))
        set_expiry(boss, "eliza", None)
        assert plugin.get_expiry("eliza") == ""

    def test_set_when_adding_a_user(self, portal, boss, plugin):
        response = boss.post(
            "@users",
            json={
                "username": "newbie",
                "email": "newbie@example.org",
                "password": PASSWORD,
                FIELD: days(10),
            },
        )
        assert response.status_code == 201, response.text
        transaction.begin()
        assert plugin.get_expiry("newbie") == days(10)

    def test_users_cant_change_their_own(self, portal, boss, plugin):
        set_expiry(boss, "eliza", days(3))
        with session(portal, "eliza") as s:
            response = s.patch("@users/eliza", json={FIELD: days(300)})
            assert response.status_code == 401
            response = s.patch("@users/eliza", json={FIELD: None})
            assert response.status_code == 401
            # Saving their other details, with the same date, still works.
            response = s.patch(
                "@users/eliza", json={"fullname": "Eliza M.", FIELD: days(3)}
            )
            assert response.status_code == 204
        transaction.begin()
        assert plugin.get_expiry("eliza") == days(3)
        assert api.user.get(userid="eliza").getProperty("fullname") == "Eliza M."


class TestLoggingIn:
    def test_no_date(self, portal):
        assert login(portal, "eliza").status_code == 200

    def test_future_date(self, portal, boss):
        set_expiry(boss, "eliza", days(1))
        assert login(portal, "eliza").status_code == 200

    def test_last_day_still_works(self, portal, boss):
        set_expiry(boss, "eliza", days(0))
        assert login(portal, "eliza").status_code == 200

    def test_expired(self, portal, boss):
        set_expiry(boss, "eliza", days(-1))
        assert login(portal, "eliza").status_code == 401
        # Others are not affected.
        assert login(portal, "editor").status_code == 200

    def test_expired_basic_auth(self, portal, boss):
        set_expiry(boss, "eliza", days(-1))
        with session(portal, "eliza") as s:
            assert s.get("@users/eliza").status_code == 401

    def test_token_stops_working(self, portal, boss):
        token = login(portal, "eliza").json()["token"]
        with session(portal) as s:
            s.headers["Authorization"] = f"Bearer {token}"
            assert s.get("@users/eliza").status_code == 200
            set_expiry(boss, "eliza", days(-1))
            assert s.get("@users/eliza").status_code == 401
            # Public pages still work, as for anyone.
            assert s.get("").status_code == 200

    def test_clearing_lets_them_back_in(self, portal, boss):
        set_expiry(boss, "eliza", days(-1))
        assert login(portal, "eliza").status_code == 401
        set_expiry(boss, "eliza", "")
        assert login(portal, "eliza").status_code == 200

    def test_site_owner_unaffected(self, portal):
        with session(portal, SITE_OWNER_NAME, SITE_OWNER_PASSWORD) as s:
            assert s.get("@users").status_code == 200


class TestNotifications:
    def run(self, portal):
        from imsss_2025.user_expiry.notify import notify_expired_users

        transaction.begin()
        portal.MailHost.reset()
        sent = notify_expired_users()
        transaction.commit()
        return sent, [email.message_from_bytes(m) for m in portal.MailHost.messages]

    def test_nothing_due(self, portal, boss):
        set_expiry(boss, "eliza", days(0))
        sent, messages = self.run(portal)
        assert sent == [] and messages == []

    def test_expired_once(self, portal, boss):
        set_expiry(boss, "eliza", days(-1))
        sent, messages = self.run(portal)
        assert sent == ["eliza"]
        assert sorted(m["To"] for m in messages) == [
            "boss@example.org",
            "siteadmin@example.org",
        ]
        message = messages[0]
        subject = str(
            email.header.make_header(email.header.decode_header(message["Subject"]))
        )
        assert subject == "Eliza Member's account on the IMSSS site has expired"
        body = message.get_payload(decode=True).decode()
        assert "eliza@example.org" in body
        assert "/controlpanel/users" in body
        # Not again.
        sent, messages = self.run(portal)
        assert sent == [] and messages == []

    def test_new_date_notifies_again(self, portal, boss):
        set_expiry(boss, "eliza", days(-1))
        self.run(portal)
        set_expiry(boss, "eliza", days(-2))
        sent, messages = self.run(portal)
        assert sent == ["eliza"] and len(messages) == 2

    def test_expired_admins_arent_told(self, portal, boss):
        set_expiry(boss, "siteadmin", days(-3))
        set_expiry(boss, "eliza", days(-1))
        sent, messages = self.run(portal)
        assert sorted(sent) == ["eliza", "siteadmin"]
        assert {m["To"] for m in messages} == {"boss@example.org"}

    def test_view_refuses_visitors(self, portal):
        with session(portal) as s:
            s.headers["X-Forwarded-For"] = "203.0.113.9"
            response = s.get("@@notify-expired-users")
        assert response.status_code == 401

    def test_view_from_the_server(self, portal, boss):
        set_expiry(boss, "eliza", days(-1))
        with session(portal) as s:
            response = s.get("@@notify-expired-users")
        assert response.status_code == 200
        assert "1 expired" in response.text

    def test_view_for_a_manager(self, portal, boss):
        response = boss.get(
            "@@notify-expired-users", headers={"X-Forwarded-For": "203.0.113.9"}
        )
        assert response.status_code == 200


def subject_of(message):
    return str(email.header.make_header(email.header.decode_header(message["Subject"])))


class TestWarnings:
    def run(self, portal, monkeypatch=None, days_later=0):
        from imsss_2025.user_expiry import notify

        if monkeypatch is not None:
            later = site_today() + timedelta(days=days_later)
            monkeypatch.setattr(notify, "site_today", lambda: later)
        transaction.begin()
        portal.MailHost.reset()
        sent = notify.warn_expiring_users()
        transaction.commit()
        messages = [email.message_from_bytes(m) for m in portal.MailHost.messages]
        return sent, messages

    def to(self, messages):
        return sorted(m["To"] for m in messages)

    def test_nothing_until_14_days(self, portal, boss):
        set_expiry(boss, "eliza", days(15))
        assert self.run(portal) == ([], [])

    def test_14_days_before(self, portal, boss):
        set_expiry(boss, "eliza", days(14))
        sent, messages = self.run(portal)
        assert sorted(sent) == [("eliza", "admin"), ("eliza", "user-first")]
        assert self.to(messages) == [
            "boss@example.org",
            "eliza@example.org",
            "siteadmin@example.org",
        ]
        to_user = next(m for m in messages if m["To"] == "eliza@example.org")
        assert subject_of(to_user).startswith(
            "Your account on the IMSSS website expires on "
        )
        body = to_user.get_payload(decode=True).decode()
        assert "Hello Eliza Member," in body
        assert "in 14 days" in body
        to_admin = next(m for m in messages if m["To"] == "boss@example.org")
        assert subject_of(to_admin).startswith("Eliza Member's account on the IMSSS")
        body = to_admin.get_payload(decode=True).decode()
        assert "They are being emailed about it too." in body
        assert "/controlpanel/users" in body
        # Not again the next day.
        assert self.run(portal) == ([], [])

    def test_the_day_before(self, portal, boss, monkeypatch):
        set_expiry(boss, "eliza", days(14))
        self.run(portal)
        assert self.run(portal, monkeypatch, 12) == ([], [])
        sent, messages = self.run(portal, monkeypatch, 13)
        assert sent == [("eliza", "user-last")]
        assert self.to(messages) == ["eliza@example.org"]
        body = messages[0].get_payload(decode=True).decode()
        assert "at the end of tomorrow" in body
        assert self.run(portal, monkeypatch, 14) == ([], [])

    def test_date_set_late(self, portal, boss):
        set_expiry(boss, "eliza", days(5))
        sent, _ = self.run(portal)
        assert sorted(sent) == [("eliza", "admin"), ("eliza", "user-first")]

    def test_date_set_for_today(self, portal, boss):
        set_expiry(boss, "eliza", days(0))
        sent, messages = self.run(portal)
        assert sorted(sent) == [("eliza", "admin"), ("eliza", "user-last")]
        to_user = next(m for m in messages if m["To"] == "eliza@example.org")
        assert "at the end of today" in to_user.get_payload(decode=True).decode()

    def test_new_date_starts_over(self, portal, boss):
        set_expiry(boss, "eliza", days(10))
        self.run(portal)
        set_expiry(boss, "eliza", days(12))
        sent, _ = self.run(portal)
        assert sorted(sent) == [("eliza", "admin"), ("eliza", "user-first")]

    def test_expired_accounts_arent_warned(self, portal, boss):
        set_expiry(boss, "eliza", days(-1))
        assert self.run(portal) == ([], [])

    def test_user_without_email(self, portal, boss):
        api.user.get(userid="eliza").setMemberProperties({"email": ""})
        transaction.commit()
        set_expiry(boss, "eliza", days(14))
        sent, messages = self.run(portal)
        assert sent == [("eliza", "admin")]
        assert self.to(messages) == ["boss@example.org", "siteadmin@example.org"]
        body = messages[0].get_payload(decode=True).decode()
        assert "They have no email address" in body

    def test_admin_gets_the_user_warning(self, portal, boss):
        set_expiry(boss, "siteadmin", days(14))
        _, messages = self.run(portal)
        to_siteadmin = [m for m in messages if m["To"] == "siteadmin@example.org"]
        assert len(to_siteadmin) == 1
        assert subject_of(to_siteadmin[0]).startswith("Your account")
        assert "boss@example.org" in self.to(messages)

    def test_users_see_their_own_date(self, portal, boss):
        set_expiry(boss, "eliza", days(10))
        with session(portal, "eliza") as s:
            assert s.get("@users/eliza").json()[FIELD] == days(10)

    def test_view_sends_warnings(self, portal, boss):
        set_expiry(boss, "eliza", days(3))
        with session(portal) as s:
            response = s.get("@@notify-expired-users")
        assert response.status_code == 200
        assert "Sent 2 warning(s)" in response.text

    def test_plugin_from_before_warnings(self, portal, boss, plugin):
        del plugin._warned
        set_expiry(boss, "eliza", days(14))
        sent, _ = self.run(portal)
        assert len(sent) == 2
        assert self.run(portal) == ([], [])


class TestClassicSessionCookie:
    def test_expired_ticket_is_blanked(self, portal, boss, plugin):
        from plone.session import tktauth

        ticket = tktauth.createTicket(b"secret", "eliza")
        credentials = {"source": "plone.session", "cookie": ticket}
        plugin.authenticateCredentials(credentials)
        assert credentials["cookie"] == ticket
        set_expiry(boss, "eliza", days(-1))
        plugin = portal.acl_users[PLUGIN_ID]
        plugin.authenticateCredentials(credentials)
        assert credentials["cookie"] == b""
