/**
 * The expiry date of a user's account, for the Users control panel:
 * "Expires 31 January 2027", or "Expired 31 January 2026" once it has
 * passed. Nothing for an account without one.
 */
import { defineMessages, useIntl } from 'react-intl';
import config from '@plone/volto/registry';
import { formatExpiry, isExpired } from './expiry';

const messages = defineMessages({
  expires: {
    id: 'Expires {date}',
    defaultMessage: 'Expires {date}',
  },
  expired: {
    id: 'Expired {date}',
    defaultMessage: 'Expired {date}',
  },
  expiredTitle: {
    id: "This account has expired: the user can't log in.",
    defaultMessage: "This account has expired: the user can't log in.",
  },
});

const UserExpiry = ({ expiry }) => {
  const intl = useIntl();
  if (!expiry) return null;
  const expired = isExpired(expiry, config.settings.siteTimeZone);
  const date = formatExpiry(expiry, intl.locale);
  return (
    <span
      className={`user-expiry${expired ? ' expired' : ''}`}
      title={expired ? intl.formatMessage(messages.expiredTitle) : undefined}
    >
      {intl.formatMessage(expired ? messages.expired : messages.expires, {
        date,
      })}
    </span>
  );
};

export default UserExpiry;
