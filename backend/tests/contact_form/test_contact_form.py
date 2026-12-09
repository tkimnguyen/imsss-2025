from imsss_2025.contact_form import RECORD
from imsss_2025.contact_form import services
from plone import api
from plone.app.testing import setRoles
from plone.app.testing import TEST_USER_ID
from plone.restapi.testing import RelativeSession
from Products.CMFPlone.tests.utils import MockMailHost
from Products.MailHost.interfaces import IMailHost
from zope.component import getSiteManager

import email
import pytest
import time
import transaction


PASSWORD = "secret-password-123"  # noqa: S105
FROM = "site@example.org"
RECIPIENT = "office@example.org"


@pytest.fixture
def portal(functional):
    portal = functional["portal"]
    setRoles(portal, TEST_USER_ID, ["Manager"])
    for user_id, role in (("siteadmin", "Site Administrator"), ("editor", "Editor")):
        api.user.create(
            username=user_id,
            email=f"{user_id}@example.org",
            password=PASSWORD,
            roles=[role],
        )
    portal._original_MailHost = portal.MailHost
    mailhost = MockMailHost("MailHost")
    portal.MailHost = mailhost
    getSiteManager(portal).registerUtility(mailhost, provided=IMailHost)
    api.portal.set_registry_record("plone.email_from_address", FROM)
    api.portal.set_registry_record("plone.email_from_name", "IMSSS")
    transaction.commit()
    yield portal
    portal.MailHost = portal._original_MailHost
    getSiteManager(portal).registerUtility(portal.MailHost, provided=IMailHost)
    transaction.commit()


def session(portal, user=None, password=PASSWORD):
    s = RelativeSession(portal.absolute_url())
    s.headers.update({"Accept": "application/json"})
    if user:
        s.auth = (user, password)
    return s


@pytest.fixture
def anon(portal):
    s = session(portal)
    yield s
    s.close()


@pytest.fixture
def admin(portal):
    s = session(portal, "siteadmin")
    yield s
    s.close()


def old_token(seconds=10):
    return services.make_token(now=time.time() - seconds)


def message(**extra):
    return {
        "name": "Ada Visitor",
        "from": "ada@example.org",
        "subject": "Hello",
        "message": "A question about the congress.",
        **extra,
    }


def sent(portal):
    return [email.message_from_bytes(m) for m in portal.MailHost.messages]


class TestControlpanel:
    def test_field_in_mail_panel(self, admin):
        result = admin.get("/@controlpanels/mail").json()
        assert "contact_form_recipient" in result["schema"]["properties"]
        assert "contact_form_recipient" in result["data"]

    def test_set_and_clear(self, portal, admin):
        response = admin.patch(
            "/@controlpanels/mail", json={"contact_form_recipient": RECIPIENT}
        )
        assert response.status_code == 204
        transaction.begin()
        assert api.portal.get_registry_record(RECORD) == RECIPIENT
        admin.patch("/@controlpanels/mail", json={"contact_form_recipient": None})
        transaction.begin()
        assert not api.portal.get_registry_record(RECORD)

    def test_rejects_non_email(self, portal, admin):
        response = admin.patch(
            "/@controlpanels/mail", json={"contact_form_recipient": "not an address"}
        )
        assert response.status_code == 400
        transaction.begin()
        assert not api.portal.get_registry_record(RECORD)

    def test_editor_cannot_read_or_change(self, portal):
        editor = session(portal, "editor")
        assert editor.get("/@controlpanels/mail").status_code == 401
        response = editor.patch(
            "/@controlpanels/mail", json={"contact_form_recipient": RECIPIENT}
        )
        assert response.status_code == 401
        editor.close()

    def test_standard_panel_without_the_record(self, portal, admin):
        api.portal.get_tool("portal_registry").records.__delitem__(RECORD)
        transaction.commit()
        result = admin.get("/@controlpanels/mail").json()
        assert "contact_form_recipient" not in result["schema"]["properties"]
        assert result["data"]["email_from_address"] == FROM


class TestSending:
    def test_to_recipient(self, portal, anon):
        api.portal.set_registry_record(RECORD, RECIPIENT)
        transaction.commit()
        response = anon.post("/@email-notification", json=message(token=old_token()))
        assert response.status_code == 204
        transaction.begin()
        [msg] = sent(portal)
        assert msg["To"] == RECIPIENT
        assert FROM in msg["From"]
        assert msg["Reply-To"] == "ada@example.org"
        assert "A question about the congress." in msg.get_payload(decode=True).decode()

    def test_to_from_address_when_empty(self, portal, anon):
        response = anon.post("/@email-notification", json=message(token=old_token()))
        assert response.status_code == 204
        transaction.begin()
        [msg] = sent(portal)
        assert msg["To"] == FROM
        assert msg["Reply-To"] == "ada@example.org"

    def test_classic_form_is_off(self, portal, anon):
        response = anon.get("/contact-info")
        assert response.status_code == 404


class TestSpam:
    def test_token(self, anon):
        response = anon.get("/@contact-form-token")
        assert response.status_code == 200
        assert "no-store" in response.headers["Cache-Control"]
        services.check_token(response.json()["token"], now=time.time() + 10)

    def test_without_token(self, portal, anon):
        response = anon.post("/@email-notification", json=message())
        assert response.status_code == 400
        assert "reload the page" in response.json()["message"]
        transaction.begin()
        assert sent(portal) == []

    def test_forged_token(self, portal, anon):
        token = f"{int(time.time()) - 10}.{'0' * 64}"
        response = anon.post("/@email-notification", json=message(token=token))
        assert response.status_code == 400
        transaction.begin()
        assert sent(portal) == []

    def test_too_soon(self, portal, anon):
        response = anon.post(
            "/@email-notification", json=message(token=services.make_token())
        )
        assert response.status_code == 400
        assert "wait a few seconds" in response.json()["message"]

    def test_expired(self, portal, anon):
        token = old_token(services.MAX_SECONDS + 60)
        response = anon.post("/@email-notification", json=message(token=token))
        assert response.status_code == 400
        assert "reload the page" in response.json()["message"]

    def test_honeypot(self, portal, anon):
        response = anon.post(
            "/@email-notification",
            json=message(token=old_token(), website="http://spam.example"),
        )
        assert response.status_code == 204
        transaction.begin()
        assert sent(portal) == []

    def test_still_needs_from_and_message(self, anon):
        response = anon.post(
            "/@email-notification", json={"token": old_token(), "name": "x"}
        )
        assert response.status_code == 400
