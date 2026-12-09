/**
 * Account expiry dates, as the backend's user_expiry plugin keeps them:
 * YYYY-MM-DD, and the user can log in until that day ends in the site's
 * time zone.
 */

/** Today's date in the given time zone, as YYYY-MM-DD. */
export const todayIn = (timeZone, now = new Date()) =>
  // en-CA formats dates as YYYY-MM-DD.
  new Intl.DateTimeFormat('en-CA', {
    timeZone: timeZone || undefined,
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
  }).format(now);

/** Whether the expiry date has passed, or null when there's no date. */
export const isExpired = (expiry, timeZone, now = new Date()) => {
  if (!expiry) return null;
  return todayIn(timeZone, now) > expiry.slice(0, 10);
};

/** "31 January 2027", in the given locale. */
export const formatExpiry = (expiry, locale = 'en') => {
  const [year, month, day] = expiry.slice(0, 10).split('-').map(Number);
  return new Intl.DateTimeFormat(locale, {
    timeZone: 'UTC',
    year: 'numeric',
    month: 'long',
    day: 'numeric',
  }).format(Date.UTC(year, month - 1, day));
};
