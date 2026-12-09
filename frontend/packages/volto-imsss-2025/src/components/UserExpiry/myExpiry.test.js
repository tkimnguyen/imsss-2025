import { GET_MY_EXPIRY, getMyExpiry, myExpiry } from './myExpiry';

describe('the logged-in user’s expiry date', () => {
  it('asks for the user', () => {
    expect(getMyExpiry('eliza').request.path).toBe('/@users/eliza');
  });

  it('keeps the date', () => {
    let state = myExpiry(undefined, {
      type: `${GET_MY_EXPIRY}_PENDING`,
      userId: 'eliza',
    });
    expect(state).toEqual({ userId: 'eliza', expiry: null, loaded: false });
    state = myExpiry(state, {
      type: `${GET_MY_EXPIRY}_SUCCESS`,
      userId: 'eliza',
      result: { id: 'eliza', expiry_date: '2027-01-31' },
    });
    expect(state).toEqual({
      userId: 'eliza',
      expiry: '2027-01-31',
      loaded: true,
    });
  });

  it('has no date when the user has none, or on an error', () => {
    expect(
      myExpiry(undefined, {
        type: `${GET_MY_EXPIRY}_SUCCESS`,
        userId: 'eliza',
        result: { id: 'eliza', expiry_date: null },
      }).expiry,
    ).toBeNull();
    expect(
      myExpiry(undefined, { type: `${GET_MY_EXPIRY}_FAIL`, userId: 'eliza' })
        .expiry,
    ).toBeNull();
  });
});
