---
myst:
  html_meta:
    "description": "How to make a user's account on new.imsss.net stop working after a date"
    "property=og:description": "How to make a user's account on new.imsss.net stop working after a date"
    "property=og:title": "Make an account expire"
    "keywords": "Plone, IMSSS 2025, users, expiry date, account, Site Administrator"
---

# Make an account expire

This guide is for Managers and Site Administrators of new.imsss.net.

You can give any account an expiry date: for example, for a student who helps for one term.
The person can log in until the end of that day, US Central time.

Before then, they're warned:

- 14 days before, they get an email, and every Manager and Site Administrator gets one too, so you can give them longer if they need it;
- the day before, they get a second email;
- whenever they're logged in during those 14 days, a banner at the top of every page tells them when their account expires.
  They can close it, and it comes back once on the day before.

From the day after the expiry date:

- they can't log in;
- if they're already logged in, the site treats them as a visitor who isn't logged in;
- every Manager and Site Administrator gets an email that the account has expired.

Nothing else changes: their pages stay, and so do their roles and groups.

## Set or change the date

1. Go to {guilabel}`Site Setup` → {guilabel}`Users`.
2. In the user's row, open the {guilabel}`…` menu and choose {guilabel}`Edit`.
3. Set {guilabel}`Expiry date`, and save.

The date then shows under the user's name.
Once it has passed, it says "Expired" in red.

You can also set it when you add a user.

## Let someone log in again

Change their expiry date to a later day, or clear it with the {guilabel}`×` next to the date, and save.
They can log in again straight away.

If you give them a new date, the warnings and the email start over for that date.

## Things to know

- People can't change their own expiry date, and it isn't on their personal information form.
  They only see it in the warnings.
- If you set a date less than 14 days away, the first warnings go out the next morning.
  For a date of today or tomorrow, they get only the last warning.
- If the person has no email address in their account, only the Managers and Site Administrators are warned, and their email says so.
- The emails to Managers and Site Administrators go to those who have an email address in their account and whose own account hasn't expired.
- The emails are sent once a day, a little after 06:00 US Central time, so one can arrive up to a day after the account expired.
  To send them now, a Manager can open `https://new.imsss.net/++api++/@@notify-expired-users`.
- How it works is in the server reference, under {ref}`account-expiry`.
