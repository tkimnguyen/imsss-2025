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

/** "31 January 2027", in the given locale; options can add the weekday. */
export const formatExpiry = (expiry, locale = 'en', options = {}) => {
  const [year, month, day] = expiry.slice(0, 10).split('-').map(Number);
  return new Intl.DateTimeFormat(locale, {
    ...options,
    timeZone: 'UTC',
    year: 'numeric',
    month: 'long',
    day: 'numeric',
  }).format(Date.UTC(year, month - 1, day));
};

/**
 * How many days before an account expires the warnings start: the backend's
 * WARN_DAYS, in imsss_2025.user_expiry.
 */
export const WARN_DAYS = 14;

/**
 * Days from today (in the given time zone) to the expiry date: 0 on the last
 * day the user can log in, negative once it has passed, null with no date.
 */
export const daysUntil = (expiry, timeZone, now = new Date()) => {
  if (!expiry) return null;
  const toUTC = (iso) => {
    const [year, month, day] = iso.slice(0, 10).split('-').map(Number);
    return Date.UTC(year, month - 1, day);
  };
  return Math.round((toUTC(expiry) - toUTC(todayIn(timeZone, now))) / 86400000);
};

/**
 * Which warning banner is due: 'first' from WARN_DAYS before, 'last' on the
 * day before and the last day, as with the warning emails; null otherwise.
 */
export const warningPhase = (daysLeft) => {
  if (daysLeft === null || daysLeft < 0 || daysLeft > WARN_DAYS) return null;
  return daysLeft <= 1 ? 'last' : 'first';
};
