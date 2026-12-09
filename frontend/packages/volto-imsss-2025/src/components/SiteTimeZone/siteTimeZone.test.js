import { formatDate } from '@plone/volto/helpers/Utils/Date';
import { inSiteTimeZone, isoDateTime } from './siteTimeZone';

describe('dates in the site time zone', () => {
  const site = 'America/Chicago';
  // 02:35 UTC on 18 September is still 17 September in Chicago.
  const date = '2016-09-18T02:35:00+00:00';

  it("formats the day in the site's time zone", () => {
    const format = inSiteTimeZone(undefined, { long: true }, site);
    // Volto's long format: "Saturday, September 17, 2016 at 9:35 PM".
    expect(formatDate({ date, format, locale: 'en' })).toMatch(
      /^Saturday, September 17, 2016 at 9:35\sPM$/,
    );
  });

  it('keeps the time zone a caller asked for', () => {
    const format = inSiteTimeZone(
      { timeZone: 'UTC', day: 'numeric' },
      {},
      site,
    );
    expect(format.timeZone).toBe('UTC');
  });

  it('picks the same default format as Volto', () => {
    const short = inSiteTimeZone(undefined, {}, site);
    const withTime = inSiteTimeZone(undefined, { includeTime: true }, site);
    expect(short.timeStyle).toBeUndefined();
    expect(withTime.timeStyle).toBe('short');
    expect(short.timeZone).toBe(site);
  });

  it('leaves the format alone without a site time zone', () => {
    expect(inSiteTimeZone({ day: 'numeric' }, {}, undefined)).toEqual({
      day: 'numeric',
    });
  });

  it('gives an ISO datetime attribute for a Date', () => {
    const d = new Date(date);
    expect(isoDateTime(d, d)).toBe('2016-09-18T02:35:00.000Z');
    expect(isoDateTime(date, d)).toBe(date);
  });
});
