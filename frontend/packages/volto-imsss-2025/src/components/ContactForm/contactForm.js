/**
 * The contact form's spam checks (see the backend's contact_form package).
 *
 * The form fetches a token from @contact-form-token when it opens and sends
 * it with the message, with a hidden "website" field that people leave empty.
 */
import { EMAIL_NOTIFICATION } from '@plone/volto/constants/ActionTypes';

export const GET_CONTACT_FORM_TOKEN = 'IMSSS_GET_CONTACT_FORM_TOKEN';
export const HONEYPOT = 'website';

export const getContactFormToken = () => ({
  type: GET_CONTACT_FORM_TOKEN,
  request: { op: 'get', path: '/@contact-form-token' },
});

/** Volto's emailNotification action, with the token and the honeypot. */
export const sendContactMessage = (
  { from, message, name, subject },
  token,
  honeypot,
) => ({
  type: EMAIL_NOTIFICATION,
  request: {
    op: 'post',
    path: '/@email-notification',
    data: { from, message, name, subject, token, [HONEYPOT]: honeypot || '' },
  },
});

/** The server's explanation, e.g. "This form has expired…", if it gave one. */
export const errorMessage = (error) =>
  error?.response?.body?.message || error?.message || '';

const initialState = { token: null, error: null };

export const contactFormToken = (state = initialState, action = {}) => {
  switch (action.type) {
    case `${GET_CONTACT_FORM_TOKEN}_PENDING`:
      return initialState;
    case `${GET_CONTACT_FORM_TOKEN}_SUCCESS`:
      return { token: action.result?.token || null, error: null };
    case `${GET_CONTACT_FORM_TOKEN}_FAIL`:
      return { token: null, error: action.error };
    default:
      return state;
  }
};
