import { EMAIL_NOTIFICATION } from '@plone/volto/constants/ActionTypes';
import {
  contactFormToken,
  errorMessage,
  GET_CONTACT_FORM_TOKEN,
  sendContactMessage,
} from './contactForm';

describe('sendContactMessage', () => {
  it('sends the token and the honeypot with the message', () => {
    const action = sendContactMessage(
      { from: 'a@example.org', message: 'Hi', name: 'Ada', subject: 'S' },
      '123.abc',
      'spam',
    );
    expect(action.type).toBe(EMAIL_NOTIFICATION);
    expect(action.request.data).toEqual({
      from: 'a@example.org',
      message: 'Hi',
      name: 'Ada',
      subject: 'S',
      token: '123.abc',
      website: 'spam',
    });
  });

  it('sends an empty honeypot', () => {
    const action = sendContactMessage({ from: 'a', message: 'b' }, 't');
    expect(action.request.data.website).toBe('');
  });
});

describe('contactFormToken', () => {
  it('keeps the token', () => {
    const state = contactFormToken(undefined, {
      type: `${GET_CONTACT_FORM_TOKEN}_SUCCESS`,
      result: { token: '123.abc' },
    });
    expect(state.token).toBe('123.abc');
  });

  it('forgets it while fetching a new one', () => {
    const state = contactFormToken(
      { token: 'old', error: null },
      { type: `${GET_CONTACT_FORM_TOKEN}_PENDING` },
    );
    expect(state.token).toBeNull();
  });
});

describe('errorMessage', () => {
  it("prefers the server's message", () => {
    expect(
      errorMessage({
        message: 'Bad Request',
        response: { body: { message: 'This form has expired.' } },
      }),
    ).toBe('This form has expired.');
  });

  it('falls back to the error', () => {
    expect(errorMessage({ message: 'Bad Request' })).toBe('Bad Request');
    expect(errorMessage(null)).toBe('');
  });
});
