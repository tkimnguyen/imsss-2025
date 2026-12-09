/**
 * FormattedDate, customized from Volto 18.29.1.
 *
 * Volto formats dates in the time zone of whatever runs the code: UTC when
 * the server renders a page, and the visitor's own time zone in the browser.
 * The two often disagree on the day or the hour, so React found different
 * text in the server's HTML than it rendered itself ("Text content does not
 * match server-rendered HTML", minified React errors #418, #423 and #425),
 * threw the server's HTML away and rendered the page again.
 *
 * Visitors are international, so dates should stay in their own time zone.
 * This version renders in two steps:
 *
 * 1. The server, and the browser's first render, format the date in the
 *    site's time zone (config.settings.siteTimeZone), so the two match and
 *    React keeps the server's HTML.
 * 2. Once mounted in the browser, the date is formatted again in the
 *    visitor's own time zone, as Volto does.
 *
 * Visitors outside the site's time zone may see a date or time change as
 * the page finishes loading. The `datetime` attribute is the date's ISO
 * string, never a Date's toString(), which depends on the time zone. A
 * caller's own `format.timeZone` always wins.
 *
 * Compare with Volto's copy when upgrading Volto.
 */
import React from 'react';
import { useSelector } from 'react-redux';
import config from '@plone/volto/registry';
import { formatDate, long_date_format } from '@plone/volto/helpers/Utils/Date';
import {
  inSiteTimeZone,
  isoDateTime,
} from 'volto-imsss-2025/components/SiteTimeZone/siteTimeZone';
import useInBrowser from 'volto-imsss-2025/components/SiteTimeZone/useInBrowser';

const FormattedDate = ({
  date,
  format,
  long,
  includeTime,
  relative,
  className,
  locale,
  children,
}) => {
  const language = useSelector((state) => locale || state.intl.locale);
  const inBrowser = useInBrowser();
  // The site's time zone until mounted; then the visitor's (undefined).
  const timeZone = inBrowser ? undefined : config.settings.siteTimeZone;
  const toDate = (d) => (typeof d === 'string' ? new Date(d) : d);
  const new_date = new Date(toDate(date));
  // Dat check taken from https://stackoverflow.com/questions/1353684/detecting-an-invalid-date-date-instance-in-javascript#1353711
  if (Object.prototype.toString.call(new_date) === '[object Date]') {
    // it is a date
    if (isNaN(new_date)) {
      // date object is not valid
      return <span>bad date</span>;
    }
  } else {
    // not a date object
    return <span>not a date</span>;
  }

  const args = {
    date,
    long,
    includeTime,
    format: inSiteTimeZone(format, { long, includeTime }, timeZone),
    locale: language,
  };

  return (
    <time
      className={className}
      dateTime={isoDateTime(date, new_date)}
      title={new Intl.DateTimeFormat(
        language,
        inSiteTimeZone(long_date_format, {}, timeZone),
      )
        .format(new_date)
        .replace(' ', ' ')}
    >
      {children
        ? children(
            formatDate({
              ...args,
              formatToParts: true,
            }),
          )
        : formatDate(args)}
    </time>
  );
};

export default FormattedDate;
