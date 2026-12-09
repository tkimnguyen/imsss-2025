import { formatExpiry, isExpired, todayIn } from './expiry';

describe('account expiry', () => {
  const site = 'America/Chicago';
  // 1 a.m. UTC on 1 February 2027 is still 31 January in Chicago.
  const now = new Date('2027-02-01T01:00:00Z');

  it("gives today's date in the site's time zone", () => {
    expect(todayIn(site, now)).toBe('2027-01-31');
    expect(todayIn('UTC', now)).toBe('2027-02-01');
  });

  it('can still log in on the expiry date', () => {
    expect(isExpired('2027-01-31', site, now)).toBe(false);
  });

  it('has expired once the date has passed', () => {
    expect(isExpired('2027-01-30', site, now)).toBe(true);
    expect(isExpired('2027-01-31', 'UTC', now)).toBe(true);
  });

  it('has no expiry without a date', () => {
    expect(isExpired('', site, now)).toBeNull();
    expect(isExpired(null, site, now)).toBeNull();
  });

  it('formats the date without shifting the day', () => {
    expect(formatExpiry('2027-01-31', 'en')).toBe('January 31, 2027');
  });
});
