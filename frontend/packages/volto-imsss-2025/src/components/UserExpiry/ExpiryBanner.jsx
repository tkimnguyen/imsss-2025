/**
 * A banner at the top of every page for a logged-in user whose account
 * expires soon: from 14 days before, and again on the day before and the
 * last day, as with the warning emails. The user can close it; it stays
 * closed in that browser until the next warning or a new expiry date.
 *
 * Only shown after the page has loaded in the browser, so it never differs
 * from the server's HTML and it can read what the user closed.
 */
import { useEffect, useState } from 'react';
import { useDispatch, useSelector } from 'react-redux';
import { defineMessages, useIntl } from 'react-intl';
import jwtDecode from 'jwt-decode';
import config from '@plone/volto/registry';
import useInBrowser from '../SiteTimeZone/useInBrowser';
import { daysUntil, formatExpiry, warningPhase } from './expiry';
import { getMyExpiry } from './myExpiry';

const messages = defineMessages({
  inDays: {
    id: 'Your account on this site expires at the end of {date}, in {days} days.',
    defaultMessage:
      'Your account on this site expires at the end of {date}, in {days} days.',
  },
  tomorrow: {
    id: 'Your account on this site expires at the end of tomorrow, {date}.',
    defaultMessage:
      'Your account on this site expires at the end of tomorrow, {date}.',
  },
  today: {
    id: 'Your account on this site expires at the end of today, {date}.',
    defaultMessage:
      'Your account on this site expires at the end of today, {date}.',
  },
  keep: {
    id: 'To keep it, ask the site administrators to extend it.',
    defaultMessage: 'To keep it, ask the site administrators to extend it.',
  },
  close: {
    id: 'Close',
    defaultMessage: 'Close',
  },
});

const storageKey = (userId) => `imsss-expiry-banner-closed:${userId}`;

const readClosed = (userId) => {
  try {
    return window.localStorage.getItem(storageKey(userId));
  } catch {
    return null;
  }
};

const ExpiryBanner = () => {
  const intl = useIntl();
  const dispatch = useDispatch();
  const inBrowser = useInBrowser();
  const token = useSelector((state) => state.userSession?.token);
  const mine = useSelector((state) => state.myExpiry);
  let userId = null;
  try {
    userId = token ? jwtDecode(token).sub : null;
  } catch {
    userId = null;
  }

  useEffect(() => {
    if (userId && mine?.userId !== userId) {
      dispatch(getMyExpiry(userId));
    }
  }, [dispatch, userId, mine?.userId]);

  const [closed, setClosed] = useState(null);
  useEffect(() => {
    if (inBrowser && userId) setClosed(readClosed(userId));
  }, [inBrowser, userId]);

  if (!inBrowser || !userId || mine?.userId !== userId || !mine?.expiry) {
    return null;
  }
  const daysLeft = daysUntil(mine.expiry, config.settings.siteTimeZone);
  const phase = warningPhase(daysLeft);
  if (!phase) return null;
  const warning = `${mine.expiry}:${phase}`;
  if (closed === warning) return null;

  const date = formatExpiry(mine.expiry, intl.locale, { weekday: 'long' });
  const text =
    daysLeft > 1
      ? intl.formatMessage(messages.inDays, { date, days: daysLeft })
      : intl.formatMessage(
          daysLeft === 1 ? messages.tomorrow : messages.today,
          {
            date,
          },
        );

  const close = () => {
    try {
      window.localStorage.setItem(storageKey(userId), warning);
    } catch {
      // Private browsing: it stays closed until the next page load.
    }
    setClosed(warning);
  };

  return (
    <div
      className={`imsss-expiry-banner ${phase}`}
      role="status"
      aria-live="polite"
    >
      <p>
        {text} {intl.formatMessage(messages.keep)}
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
  );
};

export default ExpiryBanner;
