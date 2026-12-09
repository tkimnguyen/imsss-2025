import {
  daysUntil,
  formatExpiry,
  isExpired,
  todayIn,
  warningPhase,
} from './expiry';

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

describe('expiry warnings', () => {
  const site = 'America/Chicago';
  const now = new Date('2027-02-01T01:00:00Z'); // 31 January in Chicago

  it('counts the days left in the site time zone', () => {
    expect(daysUntil('2027-01-31', site, now)).toBe(0);
    expect(daysUntil('2027-02-01', site, now)).toBe(1);
    expect(daysUntil('2027-02-14', site, now)).toBe(14);
    expect(daysUntil('2027-01-30', site, now)).toBe(-1);
    expect(daysUntil('', site, now)).toBeNull();
  });

  it('counts across a change to summer time', () => {
    const march = new Date('2027-03-01T18:00:00Z');
    expect(daysUntil('2027-03-15', site, march)).toBe(14);
  });

  it('warns from 14 days before, then again on the last day', () => {
    expect(warningPhase(15)).toBeNull();
    expect(warningPhase(14)).toBe('first');
    expect(warningPhase(2)).toBe('first');
    expect(warningPhase(1)).toBe('last');
    expect(warningPhase(0)).toBe('last');
    expect(warningPhase(-1)).toBeNull();
    expect(warningPhase(null)).toBeNull();
  });
});
