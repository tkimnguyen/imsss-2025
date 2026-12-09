"""Email the Managers and Site Administrators about expired accounts.

A daily systemd timer on the server calls @@notify-expired-users on the
backend. Each expired account is emailed about once per expiry date: setting
a new date and letting that one pass sends another.
"""

from imsss_2025.user_expiry import is_expired
from imsss_2025.user_expiry import parse_date
from imsss_2025.user_expiry import PLUGIN_ID
from imsss_2025.user_expiry import site_today
from plone import api
from plone.protect.interfaces import IDisableCSRFProtection
from Products.Five.browser import BrowserView
from zExceptions import Unauthorized
from zope.interface import alsoProvides

import logging


logger = logging.getLogger(__name__)

ADMIN_ROLES = {"Manager", "Site Administrator"}
LOCAL_ADDRESSES = {"127.0.0.1", "::1"}


def admin_emails(exclude=()):
    """Email addresses of the Managers and Site Administrators who can log in."""
    plugin = api.portal.get().acl_users[PLUGIN_ID]
    emails = set()
    for user in api.user.get_users():
        user_id = user.getId()
        if user_id in exclude or is_expired(plugin.get_expiry(user_id)):
            continue
        if not ADMIN_ROLES & set(api.user.get_roles(user=user)):
            continue
        email = (user.getProperty("email") or "").strip()
        if email:
            emails.add(email)
    return sorted(emails)


def users_url():
    domain = api.portal.get_registry_record("volto.frontend_domain", default="")
    if not domain or "localhost" in domain:
        domain = api.portal.get().absolute_url()
    return domain.rstrip("/") + "/controlpanel/users"


def message_for(user, expiry):
    fullname = user.getProperty("fullname") or user.getUserName()
    email = user.getProperty("email") or "no email address"
    day = parse_date(expiry)
    when = f"{day:%A} {day.day} {day:%B %Y}"
    subject = f"{fullname}'s account on the IMSSS site has expired"
    body = (
        f"The account for {fullname} ({user.getUserName()}, {email}) on the "
        f"IMSSS website expired at the end of {when}. They can no longer log in.\n"
        "\n"
        "To let them log in again, change or clear their expiry date in the "
        f"Users control panel:\n{users_url()}\n"
    )
    return subject, body


def notify_expired_users():
    """Send the emails that are due. Returns the user ids that were emailed."""
    plugin = api.portal.get().acl_users[PLUGIN_ID]
    today = site_today()
    sent = []
    for user_id, expiry in plugin.expiries():
        if not is_expired(expiry, today) or plugin.was_notified(user_id):
            continue
        user = api.user.get(userid=user_id)
        if user is None:
            continue
        recipients = admin_emails(exclude={user_id})
        if not recipients:
            logger.warning("No one to tell that %s's account expired", user_id)
            continue
        subject, body = message_for(user, expiry)
        for recipient in recipients:
            api.portal.send_email(recipient=recipient, subject=subject, body=body)
        plugin.mark_notified(user_id)
        sent.append(user_id)
        logger.info(
            "Told %d admins that %s's account expired", len(recipients), user_id
        )
    return sent


def is_local_request(request):
    """A request made on the server itself, not passed on by nginx or Volto."""
    if request.getHeader("X-Forwarded-For") or request.getHeader("X-Real-IP"):
        return False
    return request.get("REMOTE_ADDR") in LOCAL_ADDRESSES


class NotifyExpiredUsers(BrowserView):
    """For the daily timer on the server, or a Manager."""

    def __call__(self):
        allowed = is_local_request(self.request) or api.user.has_permission(
            "Manage portal", obj=self.context
        )
        if not allowed:
            raise Unauthorized("Only the server or a Manager can run this.")
        alsoProvides(self.request, IDisableCSRFProtection)
        with api.env.adopt_roles(["Manager"]):
            sent = notify_expired_users()
        self.request.response.setHeader("Content-Type", "text/plain; charset=utf-8")
        return f"Emailed about {len(sent)} expired account(s).\n"
