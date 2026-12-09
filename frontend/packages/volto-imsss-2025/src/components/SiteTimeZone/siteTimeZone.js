/**
 * Format dates in the site's time zone (config.settings.siteTimeZone), so
 * the server's render and the browser's agree. See the customized
 * FormattedDate.
 */
import {
  long_date_format,
  short_date_and_time_format,
  short_date_format,
} from '@plone/volto/helpers/Utils/Date';

/**
 * The Intl format Volto's formatDate would use, with the site's time zone
 * added unless the format already names one.
 */
export const inSiteTimeZone = (
  format,
  { long, includeTime } = {},
  timeZone,
) => {
  const base = format
    ? format
    : long && !includeTime
      ? long_date_format
      : includeTime
        ? short_date_and_time_format
        : short_date_format;
  if (!timeZone || base.timeZone) return base;
  return { ...base, timeZone };
};

/** The `datetime` attribute: the string as given, or a Date as ISO. */
export const isoDateTime = (date, parsed) =>
  typeof date === 'string' ? date : parsed.toISOString();
