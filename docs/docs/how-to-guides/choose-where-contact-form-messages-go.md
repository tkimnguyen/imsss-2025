---
myst:
  html_meta:
    "description": "Send messages from the new.imsss.net contact form to the address you choose"
    "property=og:description": "Send messages from the new.imsss.net contact form to the address you choose"
    "property=og:title": "Choose where contact form messages go"
    "keywords": "Plone, IMSSS 2025, contact form, email, spam"
---

# Choose where contact form messages go

Visitors can write to IMSSS with the contact form at [new.imsss.net/contact-form](https://new.imsss.net/contact-form).
They find it with the {guilabel}`Contact us` link at the top of the footer, on every page.
You choose who receives their messages.

You need to be a Manager or a Site Administrator.

1. Open {guilabel}`Site Setup`, then {guilabel}`Mail`.
2. In {guilabel}`Contact form recipient`, enter the address that should receive the messages.
3. Select {guilabel}`Save`.

To check it, send yourself a message with the contact form.

If you leave {guilabel}`Contact form recipient` empty, messages go to the {guilabel}`Site 'From' address` on the same page.

## What the messages look like

Each message comes from the site's own address, so that it gets through spam filters, and includes the visitor's name, email address and message.
To answer the visitor, just reply: your reply goes to the address they entered.

## Spam

The contact form keeps out most automated spam:

- It refuses a message that's sent within three seconds of opening the form, or without opening it at all.
  People take longer than that to write a message, and scripts don't.
  If a visitor is too quick, the form asks them to wait a few seconds and send it again, and keeps what they wrote.
- It has a hidden field that people don't see but spam programs fill in.
  Messages with that field filled in look sent but aren't.
- If someone leaves the form open for more than a day, it asks them to reload the page.

If spam still gets through, tell the site's developers: a stronger check, such as Cloudflare Turnstile, can be added.
