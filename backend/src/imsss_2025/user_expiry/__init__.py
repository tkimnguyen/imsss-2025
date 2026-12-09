"""Optional expiry dates for user accounts.

Managers and Site Administrators set an expiry date for a user in the Users
control panel. Once that day has ended (in the site's time zone), the user
can't log in, and tokens or cookies they already have stop working. A daily
job (@@notify-expired-users) warns the user and the Managers and Site
Administrators in the WARN_DAYS before, and tells the Managers and Site
Administrators once it has expired (see notify.py).

The date is kept by a PAS plugin (see plugin.py), which also refuses changes
to it from anyone who can't manage users, so people can't change their own.
"""

from datetime import date
from datetime import datetime
from plone import api
from zoneinfo import ZoneInfo


FIELD = "expiry_date"
PLUGIN_ID = "user_expiry"
# How many days before an account expires the first warnings go out. The
# frontend's banner uses the same number.
WARN_DAYS = 14


def site_today():
    """Today's date in the site's time zone."""
    try:
        tz = api.portal.get_registry_record("plone.portal_timezone", default=None)
        zone = ZoneInfo(tz) if tz else None
    except Exception:
        zone = None
    return datetime.now(zone).date()


def parse_date(value):
    """An expiry value as a date, or None when there's no expiry."""
    if value is None or value == "":
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if hasattr(value, "asdatetime"):  # Zope DateTime
        return value.asdatetime().date()
    return date.fromisoformat(str(value).strip()[:10])


def normalize(value):
    """An expiry value as the stored string: YYYY-MM-DD, or '' for none."""
    parsed = parse_date(value)
    return parsed.isoformat() if parsed else ""


def is_expired(value, today=None):
    """True once the expiry date has passed: the user can still log in on it."""
    try:
        expiry = parse_date(value)
    except ValueError:
        return False
    if expiry is None:
        return False
    return (today or site_today()) > expiry
