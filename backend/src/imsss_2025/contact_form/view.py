"""Plone's contact-info view, sending to the contact form recipient."""

from imsss_2025.contact_form import RECORD
from plone import api
from plone.base.interfaces.controlpanel import IMailSchema
from plone.registry.interfaces import IRegistry
from Products.CMFPlone.browser.contact_info import ContactForm
from Products.CMFPlone.browser.contact_info import message_from_string
from zExceptions import NotFound
from zope.component import getUtility

import logging


logger = logging.getLogger(__name__)


def recipient():
    """The contact form recipient, or the site 'From' address."""
    registry = getUtility(IRegistry)
    from_address = registry.forInterface(IMailSchema, prefix="plone").email_from_address
    return registry.get(RECORD) or from_address


class ContactInfo(ContactForm):
    """Only @email-notification sends with it.

    Visitors use Volto's contact form, which posts to @email-notification, so
    the classic form is turned off: it would be a way around the spam checks.
    """

    def __call__(self):
        raise NotFound(self.context, "contact-info", self.request)

    def send_message(self, data):
        """As Plone does, but to the recipient, and raising if it fails
        (Plone shows a status message, which @email-notification drops)."""
        registry = getUtility(IRegistry)
        mail_settings = registry.forInterface(IMailSchema, prefix="plone")
        encoding = registry.get("plone.email_charset", "utf-8")

        data["url"] = api.portal.get().absolute_url()
        message = message_from_string(self.generate_mail(data))
        message["Reply-To"] = data["sender_from_address"]
        try:
            api.portal.get_tool("MailHost").send(
                message,
                recipient(),
                mail_settings.email_from_address,
                subject=data.get("subject"),
                charset=encoding,
            )
        except Exception:
            logger.exception("Couldn't send a contact form message")
            raise
