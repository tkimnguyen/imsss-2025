"""Account expiry dates now come from collective.accountexpiry.

new.imsss.net stored its expiry plugin, acl_users/user_expiry, while this
package had its own copy of the code. Its database record names the class
imsss_2025.user_expiry.plugin.UserExpiryPlugin, which plugin.py keeps
importable until the upgrade to 1003 (upgrades/accountexpiry.py) has saved
the record again under the add-on's class.
"""
