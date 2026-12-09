/**
 * Easy access to the Plone user guide for logged-in users:
 *
 * - a "User guide" link at the end of the personal tools menu (the person
 *   icon in the toolbar), always there;
 * - a banner at the top of the page the first time they're logged in,
 *   saying where to find the guide. Closing it, or following its link,
 *   hides it for good in that browser.
 *
 * The banner is only shown after the page has loaded in the browser, so it
 * never differs from the server's HTML and it can read what was closed.
 */
import { useEffect, useState } from 'react';
import { defineMessages, FormattedMessage, useIntl } from 'react-intl';
import { Plug } from '@plone/volto/components/manage/Pluggable';
import Icon from '@plone/volto/components/theme/Icon/Icon';
import rightArrowSVG from '@plone/volto/icons/right-key.svg';
import useInBrowser from '../SiteTimeZone/useInBrowser';
import useUserId from '../../helpers/useUserId';
import { markClosed, USER_GUIDE_URL, wasClosed } from './guide';

const messages = defineMessages({
  close: {
    id: 'Close',
    defaultMessage: 'Close',
  },
  newTab: {
    id: 'User guide (opens in a new tab)',
    defaultMessage: 'User guide (opens in a new tab)',
  },
});

const storage = () =>
  typeof window === 'undefined' ? null : window.localStorage;

const MenuItem = () => {
  const intl = useIntl();
  return (
    <li>
      <a
        href={USER_GUIDE_URL}
        target="_blank"
        rel="noopener noreferrer"
        aria-label={intl.formatMessage(messages.newTab)}
      >
        <FormattedMessage id="User guide" defaultMessage="User guide" />
        <Icon name={rightArrowSVG} size="24px" />
      </a>
    </li>
  );
};

const UserGuide = () => {
  const intl = useIntl();
  const inBrowser = useInBrowser();
  const userId = useUserId();
  const [closed, setClosed] = useState(true);

  useEffect(() => {
    if (inBrowser && userId) setClosed(wasClosed(userId, storage()));
  }, [inBrowser, userId]);

  const close = () => {
    markClosed(userId, storage());
    setClosed(true);
  };

  return (
    <>
      {userId && (
        <Plug pluggable="toolbar-user-menu" id="imsss-user-guide">
          {MenuItem}
        </Plug>
      )}
      {inBrowser && userId && !closed && (
        <div
          className="imsss-banner imsss-user-guide-banner"
          role="status"
          aria-live="polite"
        >
          <p>
            <FormattedMessage
              id="New to editing this site? The Plone {guide} explains how to add and edit pages, images and events. You'll always find it under {menuItem} in the menu behind the person icon in the editing toolbar (on a phone, tap ••• first). If you get stuck, the site administrators are happy to help."
              defaultMessage="New to editing this site? The Plone {guide} explains how to add and edit pages, images and events. You'll always find it under {menuItem} in the menu behind the person icon in the editing toolbar (on a phone, tap ••• first). If you get stuck, the site administrators are happy to help."
              values={{
                guide: (
                  <a
                    href={USER_GUIDE_URL}
                    target="_blank"
                    rel="noopener noreferrer"
                    onClick={close}
                  >
                    <FormattedMessage
                      id="user guide"
                      defaultMessage="user guide"
                    />
                  </a>
                ),
                menuItem: (
                  <strong>
                    <FormattedMessage
                      id="User guide"
                      defaultMessage="User guide"
                    />
                  </strong>
                ),
              }}
            />
          </p>
          <button
            type="button"
            className="close"
            onClick={close}
            aria-label={intl.formatMessage(messages.close)}
            title={intl.formatMessage(messages.close)}
          >
            ×
          </button>
        </div>
      )}
    </>
  );
};

export default UserGuide;
