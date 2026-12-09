"""The PAS plugin that keeps account expiry dates and enforces them.

It plays three parts:

- **Properties:** it keeps each user's expiry date and serves it as the
  ``expiry_date`` member property. It comes first among the properties
  plugins, so its value is the one people see. A change to the date from
  someone who can't manage users is refused, so people can't change or clear
  their own (plone.restapi lets users set any property on themselves).
- **Authentication:** it comes first among the authentication plugins. It
  never authenticates anyone itself. When the credentials belong to an expired
  account, it blanks them, so the plugins after it refuse them and the request
  is anonymous. That covers a login and password (Volto's @login, the classic
  login form, HTTP basic auth), a Volto token, and a classic session cookie
  that the user got before their account expired.
- **Notifications:** it remembers which expiry dates it has already emailed
  about, and which warnings it has sent before each one, so each is sent
  once.
"""

from AccessControl import ClassSecurityInfo
from AccessControl import getSecurityManager
from AccessControl import Unauthorized
from AccessControl.class_init import InitializeClass
from BTrees.OOBTree import OOBTree
from imsss_2025.user_expiry import FIELD
from imsss_2025.user_expiry import is_expired
from imsss_2025.user_expiry import normalize
from imsss_2025.user_expiry import PLUGIN_ID
from Products.PlonePAS.interfaces.plugins import IMutablePropertiesPlugin
from Products.PlonePAS.sheet import MutablePropertySheet
from Products.PluggableAuthService.interfaces.plugins import IAuthenticationPlugin
from Products.PluggableAuthService.interfaces.plugins import IPropertiesPlugin
from Products.PluggableAuthService.plugins.BasePlugin import BasePlugin
from plone.session import tktauth
from zope.interface import implementer

import logging


logger = logging.getLogger(__name__)

MANAGE_USERS = "Plone Site Setup: Users and Groups"


@implementer(
    IAuthenticationPlugin,
    IMutablePropertiesPlugin,
    IPropertiesPlugin,
)
class UserExpiryPlugin(BasePlugin):
    """Keeps and enforces account expiry dates."""

    meta_type = "IMSSS User Expiry"
    security = ClassSecurityInfo()

    def __init__(self, plugin_id=PLUGIN_ID, title="Account expiry dates"):
        self._setId(plugin_id)
        self.title = title
        self._expiry = OOBTree()
        self._notified = OOBTree()
        self._warned = OOBTree()

    # Expiry dates

    @security.private
    def get_expiry(self, user_id):
        return self._expiry.get(user_id, "")

    @security.private
    def set_expiry(self, user_id, value):
        """Set a user's expiry date, with no permission check."""
        value = normalize(value)
        if value == self.get_expiry(user_id):
            return
        if value:
            self._expiry[user_id] = value
        elif user_id in self._expiry:
            del self._expiry[user_id]
        for storage in self._storages()[1:]:
            if user_id in storage:
                del storage[user_id]

    def _storages(self):
        # _warned came after the plugin was first installed on the live site.
        if getattr(self, "_warned", None) is None:
            self._warned = OOBTree()
        return (self._expiry, self._notified, self._warned)

    @security.private
    def expiries(self):
        """(user_id, expiry date) for every user who has one."""
        return list(self._expiry.items())

    @security.private
    def was_notified(self, user_id):
        expiry = self.get_expiry(user_id)
        return bool(expiry) and self._notified.get(user_id) == expiry

    @security.private
    def mark_notified(self, user_id):
        self._notified[user_id] = self.get_expiry(user_id)

    @security.private
    def was_warned(self, user_id, kind):
        """Whether this kind of warning went out for the current expiry date."""
        expiry = self.get_expiry(user_id)
        warned = getattr(self, "_warned", None) or {}
        sent_for, kinds = warned.get(user_id, ("", ()))
        return bool(expiry) and sent_for == expiry and kind in kinds

    @security.private
    def mark_warned(self, user_id, kind):
        expiry = self.get_expiry(user_id)
        warned = self._storages()[2]
        sent_for, kinds = warned.get(user_id, ("", ()))
        if sent_for != expiry:
            kinds = ()
        if kind not in kinds:
            warned[user_id] = (expiry, (*kinds, kind))

    # IPropertiesPlugin

    @security.private
    def getPropertiesForUser(self, user, request=None):
        if getattr(user, "isGroup", lambda: False)():
            return None
        return MutablePropertySheet(
            self.getId(),
            schema=[(FIELD, "string")],
            **{FIELD: self.get_expiry(user.getId())},
        )

    # IMutablePropertiesPlugin

    @security.private
    def setPropertiesForUser(self, user, propertysheet):
        user_id = user.getId()
        value = normalize(propertysheet.getProperty(FIELD, ""))
        if value == self.get_expiry(user_id):
            return
        portal = self._getPAS().aq_parent
        if not getSecurityManager().checkPermission(MANAGE_USERS, portal):
            raise Unauthorized("You can't change when an account expires.")
        self.set_expiry(user_id, value)
        logger.info("Account expiry for %s set to %r", user_id, value or None)

    @security.private
    def deleteUser(self, user_id):
        for storage in self._storages():
            if user_id in storage:
                del storage[user_id]

    # IAuthenticationPlugin

    @security.private
    def authenticateCredentials(self, credentials):
        """Never authenticates. Blanks the credentials of an expired account."""
        if not len(self._expiry):
            return None
        if credentials.get("token"):
            user_ids = self._user_ids_for_token(credentials["token"])
            key, blank = "token", ""
        elif credentials.get("source") == "plone.session" and credentials.get("cookie"):
            user_ids = self._user_ids_for_ticket(credentials["cookie"])
            key, blank = "cookie", b""
        elif credentials.get("login") and credentials.get("password") is not None:
            user_ids = self._user_ids_for_login(credentials["login"])
            key, blank = "password", None
        else:
            return None
        for user_id in user_ids:
            if is_expired(self.get_expiry(user_id)):
                logger.info("Refused %s for %s: the account has expired", key, user_id)
                credentials[key] = blank
                break
        return None

    def _user_ids_for_login(self, login):
        pas = self._getPAS()
        try:
            found = pas.searchUsers(login=login, exact_match=True)
        except Exception:
            logger.exception("Couldn't look up the login %s", login)
            return []
        return [info["id"] for info in found if info.get("id")]

    def _user_ids_for_token(self, token):
        # Not verified: it's only used to refuse a token, never to accept one.
        jwt_plugin = getattr(self._getPAS(), "jwt_auth", None)
        if jwt_plugin is None:
            return []
        try:
            payload = jwt_plugin._decode_token(token, verify=False)
        except Exception:
            return []
        return [payload["sub"]] if payload and payload.get("sub") else []

    def _user_ids_for_ticket(self, ticket):
        try:
            return [tktauth.splitTicket(ticket)[1]]
        except Exception:
            return []


InitializeClass(UserExpiryPlugin)
