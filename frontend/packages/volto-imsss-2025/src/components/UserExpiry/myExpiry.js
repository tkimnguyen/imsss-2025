/**
 * The logged-in user's own expiry date, for the warning banner.
 *
 * Fetched with its own action, rather than Volto's getUser, because the
 * Users control panel puts the user being edited in state.users.user.
 */
export const GET_MY_EXPIRY = 'IMSSS_GET_MY_EXPIRY';

export const getMyExpiry = (userId) => ({
  type: GET_MY_EXPIRY,
  userId,
  request: { op: 'get', path: `/@users/${encodeURIComponent(userId)}` },
});

const initialState = { userId: null, expiry: null, loaded: false };

export const myExpiry = (state = initialState, action = {}) => {
  switch (action.type) {
    case `${GET_MY_EXPIRY}_PENDING`:
      return action.userId === state.userId
        ? state
        : { ...initialState, userId: action.userId };
    case `${GET_MY_EXPIRY}_SUCCESS`:
      return {
        userId: action.userId,
        expiry: action.result?.expiry_date || null,
        loaded: true,
      };
    case `${GET_MY_EXPIRY}_FAIL`:
      return { userId: action.userId, expiry: null, loaded: true };
    default:
      return state;
  }
};
