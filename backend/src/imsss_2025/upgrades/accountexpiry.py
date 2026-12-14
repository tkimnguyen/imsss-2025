"""Move new.imsss.net's account expiry dates to collective.accountexpiry.

The site's expiry plugin, acl_users/user_expiry, was made by this package's
own copy of the code. The add-on's plugin has the same id and keeps the dates
the same way, so the plugin and its dates stay where they are. This installs
the add-on (its browser layer, the daily job and @userschema come with it),
then saves the plugin again, with acl_users, so their records name the
add-on's class rather than imsss_2025.user_expiry.plugin.

Run it as the upgrade to 1003, or with zconsole on a site without this
package's default profile, as on new.imsss.net:

    from imsss_2025.upgrades.accountexpiry import migrate
    migrate()
"""

from collective.accountexpiry.expiry import PLUGIN_ID
from collective.accountexpiry.plugin import UserExpiryPlugin
from plone import api

import logging


logger = logging.getLogger(__name__)


def migrate(context=None):
    setup = api.portal.get_tool("portal_setup")
    setup.runAllImportStepsFromProfile("profile-collective.accountexpiry:default")
    pas = api.portal.get().acl_users
    plugin = pas._getOb(PLUGIN_ID, None)
    if plugin is None:
        return None
    if not isinstance(plugin, UserExpiryPlugin):
        raise TypeError(f"acl_users/{PLUGIN_ID} is a {type(plugin)}")
    plugin._p_changed = True
    pas._p_changed = True
    logger.info(
        "Saved acl_users/%s as the add-on's plugin, with %d expiry dates",
        PLUGIN_ID,
        len(plugin._expiry),
    )
    return plugin
