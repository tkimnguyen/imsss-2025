"""Email about accounts that are about to expire, and that have expired.

A daily systemd timer on the server calls @@notify-expired-users on the
backend. It sends:

- the user a warning 14 days before their account expires, and another the
  day before;
- the Managers and Site Administrators a warning 14 days before;
- the Managers and Site Administrators an email once it has expired.

Each is sent once per expiry date: setting a new date starts them over. A
date set less than 14 days away gets its warnings on the next run, and one
set for tomorrow or today only gets the last one.
"""

from imsss_2025.user_expiry import is_expired
from imsss_2025.user_expiry import parse_date
from imsss_2025.user_expiry import PLUGIN_ID
from imsss_2025.user_expiry import site_today
from imsss_2025.user_expiry import WARN_DAYS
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


def long_date(day):
    return f"{day:%A} {day.day} {day:%B %Y}"


def in_days(days_left):
    if days_left == 0:
        return "today"
    if days_left == 1:
        return "tomorrow"
    return f"in {days_left} days"


def message_for(user, expiry):
    fullname = user.getProperty("fullname") or user.getUserName()
    email = user.getProperty("email") or "no email address"
    when = long_date(parse_date(expiry))
    subject = f"{fullname}'s account on the IMSSS site has expired"
    body = (
        f"The account for {fullname} ({user.getUserName()}, {email}) on the "
        f"IMSSS website expired at the end of {when}. They can no longer log in.\n"
        "\n"
        "To let them log in again, change or clear their expiry date in the "
        f"Users control panel:\n{users_url()}\n"
    )
    return subject, body


def user_warning_for(user, expiry, days_left):
    fullname = user.getProperty("fullname") or user.getUserName()
    day = parse_date(expiry)
    subject = f"Your account on the IMSSS website expires on {day.day} {day:%B %Y}"
    if days_left > 1:
        end = f"at the end of {long_date(day)}, in {days_left} days"
    else:
        end = f"at the end of {in_days(days_left)}, {long_date(day)}"
    body = (
        f"Hello {fullname},\n"
        "\n"
        f"Your account ({user.getUserName()}) on the IMSSS website will expire "
        f"{end}. After that you won't be able to log in.\n"
        "\n"
        "If you need it for longer, reply to this email and the site "
        "administrators can extend it.\n"
    )
    return subject, body


def admin_warning_for(user, expiry, days_left):
    fullname = user.getProperty("fullname") or user.getUserName()
    email = (user.getProperty("email") or "").strip()
    day = parse_date(expiry)
    subject = f"{fullname}'s account on the IMSSS site expires on {day.day} {day:%B %Y}"
    told = (
        "They are being emailed about it too."
        if email
        else "They have no email address, so they haven't been told."
    )
    body = (
        f"The account for {fullname} ({user.getUserName()}, "
        f"{email or 'no email address'}) on the IMSSS website will expire at "
        f"the end of {long_date(day)}, {in_days(days_left)}. {told}\n"
        "\n"
        "To give them longer, change or clear their expiry date in the Users "
        f"control panel:\n{users_url()}\n"
    )
    return subject, body


def warnings_due(days_left):
    """The kinds of warning due with this many days left, earliest first."""
    if days_left < 0 or days_left > WARN_DAYS:
        return []
    if days_left <= 1:
        return ["admin", "user-last"]
    return ["admin", "user-first"]


def warn_expiring_users():
    """Send the warnings that are due. Returns (user id, kind) for each sent."""
    plugin = api.portal.get().acl_users[PLUGIN_ID]
    today = site_today()
    sent = []
    for user_id, expiry in plugin.expiries():
        try:
            days_left = (parse_date(expiry) - today).days
        except (TypeError, ValueError):
            continue
        due = [
            kind
            for kind in warnings_due(days_left)
            if not plugin.was_warned(user_id, kind)
        ]
        if not due:
            continue
        user = api.user.get(userid=user_id)
        if user is None:
            continue
        for kind in due:
            if kind == "admin":
                recipients = admin_emails(exclude={user_id})
                subject, body = admin_warning_for(user, expiry, days_left)
            else:
                email = (user.getProperty("email") or "").strip()
                recipients = [email] if email else []
                subject, body = user_warning_for(user, expiry, days_left)
            for recipient in recipients:
                api.portal.send_email(recipient=recipient, subject=subject, body=body)
            plugin.mark_warned(user_id, kind)
            if recipients:
                sent.append((user_id, kind))
                logger.info(
                    "Warned %d people (%s) that %s's account expires on %s",
                    len(recipients),
                    kind,
                    user_id,
                    expiry,
                )
    return sent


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
            warned = warn_expiring_users()
            sent = notify_expired_users()
        self.request.response.setHeader("Content-Type", "text/plain; charset=utf-8")
        return (
            f"Sent {len(warned)} warning(s) about accounts expiring soon.\n"
            f"Emailed about {len(sent)} expired account(s).\n"
        )
