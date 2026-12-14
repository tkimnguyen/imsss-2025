"""The site uses collective.accountexpiry; its own tests cover the feature."""

from collective.accountexpiry.expiry import FIELD
from collective.accountexpiry.expiry import PLUGIN_ID
from collective.accountexpiry.plugin import UserExpiryPlugin
from imsss_2025.upgrades.accountexpiry import migrate
from plone.app.testing import setRoles
from plone.app.testing import TEST_USER_ID

import pytest
import transaction


@pytest.fixture
def portal(functional):
    portal = functional["portal"]
    setRoles(portal, TEST_USER_ID, ["Manager"])
    return portal


def stored_class(obj):
    """The class names in obj's database record."""
    data, _serial = obj._p_jar.db().storage.load(obj._p_oid)
    return data


class TestAddon:
    def test_addon_installed(self, portal, installer):
        assert installer.is_product_installed("collective.accountexpiry")

    def test_plugin_is_the_addons(self, portal):
        assert isinstance(portal.acl_users[PLUGIN_ID], UserExpiryPlugin)

    def test_old_name_is_the_addons_class(self):
        from imsss_2025.user_expiry.plugin import UserExpiryPlugin as Old

        assert Old is UserExpiryPlugin

    def test_field_in_schema(self, portal):
        from plone.app.users.browser.schemaeditor import serialize_ttw_schema

        assert serialize_ttw_schema().count(f'name="{FIELD}"') == 1


class TestMigrate:
    def test_keeps_the_dates(self, portal):
        plugin = portal.acl_users[PLUGIN_ID]
        plugin._expiry["eliza"] = "2027-01-31"
        plugin._notified["old"] = "2026-01-01"
        transaction.commit()
        migrate()
        transaction.commit()
        plugin = portal.acl_users[PLUGIN_ID]
        assert plugin._expiry["eliza"] == "2027-01-31"
        assert plugin._notified["old"] == "2026-01-01"

    def test_records_name_the_addons_class(self, portal):
        migrate()
        transaction.commit()
        plugin = portal.acl_users[PLUGIN_ID]
        assert b"collective.accountexpiry.plugin" in stored_class(plugin)
        assert b"imsss_2025.user_expiry" not in stored_class(plugin)
        assert b"imsss_2025.user_expiry" not in stored_class(portal.acl_users)

    def test_repeatable(self, portal):
        migrate()
        migrate()
        plugins = portal.acl_users.plugins
        from collective.accountexpiry.install import INTERFACES

        for iface in INTERFACES:
            assert plugins.listPluginIds(iface)[0] == PLUGIN_ID
