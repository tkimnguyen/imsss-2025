"""@contact-form-token, and @email-notification with spam checks."""

from plone.keyring.interfaces import IKeyManager
from plone.restapi.deserializer import json_body
from plone.restapi.services import Service
from plone.restapi.services.email_notification.post import EmailNotificationPost
from zExceptions import BadRequest
from zope.component import getUtility

import hashlib
import hmac
import logging
import time


logger = logging.getLogger(__name__)

# People take longer than this to fill in the form; scripts don't.
MIN_SECONDS = 3
# After this, the visitor is asked to reload the page.
MAX_SECONDS = 24 * 60 * 60
HONEYPOT = "website"

EXPIRED = "This form has expired. Please reload the page and try again."
TOO_SOON = "That was quick! Please wait a few seconds and send it again."


def _sign(issued, key):
    return hmac.new(
        key.encode("utf-8"), f"contact-form:{issued}".encode(), hashlib.sha256
    ).hexdigest()


def make_token(now=None):
    issued = int(now if now is not None else time.time())
    return f"{issued}.{_sign(issued, getUtility(IKeyManager).secret())}"


def check_token(token, now=None):
    """Raise BadRequest unless the token is ours and of the right age."""
    now = now if now is not None else time.time()
    try:
        issued_text, signature = str(token).split(".", 1)
        issued = int(issued_text)
    except ValueError:
        raise BadRequest(EXPIRED) from None
    # Any key still in the ring, in case it was rotated since.
    keys = [key for key in getUtility(IKeyManager)["_system"] if key]
    if not any(hmac.compare_digest(_sign(issued, key), signature) for key in keys):
        raise BadRequest(EXPIRED)
    age = now - issued
    if age > MAX_SECONDS or age < -60:
        raise BadRequest(EXPIRED)
    if age < MIN_SECONDS:
        raise BadRequest(TOO_SOON)


class ContactFormTokenGet(Service):
    def reply(self):
        self.request.response.setHeader("Cache-Control", "no-store, private")
        return {"token": make_token()}


class CheckedEmailNotificationPost(EmailNotificationPost):
    def reply(self):
        data = json_body(self.request)
        if str(data.get(HONEYPOT) or "").strip():
            # Look like it worked, so the sender doesn't try again.
            logger.info("Dropped a contact form message with the honeypot filled in")
            return self.reply_no_content()
        check_token(data.get("token"))
        return super().reply()
