"""The Mail control panel, with the contact form recipient."""

from imsss_2025.contact_form import RECORD
from plone.base.interfaces.controlpanel import IMailSchema
from plone.registry.interfaces import IRegistry
from plone.restapi.controlpanels.registry import MailControlpanel
from plone.restapi.interfaces import IControlpanelLayer
from Products.CMFPlone.RegistrationTool import checkEmailAddress
from Products.CMFPlone.RegistrationTool import EmailAddressInvalid
from zope import schema
from zope.component import adapter
from zope.component import getUtility
from zope.schema import ValidationError

import plone.base.interfaces.siteroot


class InvalidEmailAddress(ValidationError):
    __doc__ = "Enter a valid email address."


def is_email_address(value):
    try:
        checkEmailAddress(value)
    except EmailAddressInvalid:
        raise InvalidEmailAddress(value) from None
    return True


class IMailWithContactSchema(IMailSchema):
    # The record name is the prefix, "plone", and the field name.
    contact_form_recipient = schema.ASCIILine(
        title="Contact form recipient",
        description=(
            "Messages sent with the site's contact form go to this address. "
            "Leave it empty to send them to the site 'From' address."
        ),
        required=False,
        constraint=is_email_address,
    )


@adapter(plone.base.interfaces.siteroot.IPloneSiteRoot, IControlpanelLayer)
class MailWithContactControlpanel(MailControlpanel):
    """Registered for IPloneSiteRoot, so it's chosen over plone.restapi's,
    which is for any context. Until the record is installed it's the
    standard panel."""

    @property
    def schema(self):
        if RECORD in getUtility(IRegistry).records:
            return IMailWithContactSchema
        return IMailSchema
