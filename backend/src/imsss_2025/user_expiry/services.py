"""@userschema without the expiry date for people who can't manage users.

The field is in the profile schema so that Site Administrators get it in the
Users control panel, but people shouldn't see it on their own personal
information form, where they couldn't change it anyway.
"""

from imsss_2025.user_expiry import FIELD
from imsss_2025.user_expiry.plugin import MANAGE_USERS
from plone import api
from plone.restapi.services.userschema.user import UserSchemaGet


class ExpiryAwareUserSchemaGet(UserSchemaGet):
    def reply(self):
        result = super().reply()
        if not isinstance(result, dict) or "properties" not in result:
            return result
        if api.user.has_permission(MANAGE_USERS, obj=api.portal.get()):
            return result
        result["properties"].pop(FIELD, None)
        result["required"] = [name for name in result["required"] if name != FIELD]
        for fieldset in result.get("fieldsets", []):
            fieldset["fields"] = [name for name in fieldset["fields"] if name != FIELD]
        return result
