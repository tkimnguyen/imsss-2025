"""Where the contact form sends messages, and keeping spam out of it.

Plone sends contact form messages to the site's "From" address. This adds a
"Contact form recipient" field to the Mail control panel: when it's set,
messages go there instead. They're still sent from the "From" address, which
the mail relay requires, with Reply-To set to the visitor.

Against spam, @email-notification also wants a token from
@contact-form-token, which the contact form fetches when it opens: a message
sent too soon after (by a script) or without one is refused. A message whose
hidden "website" field (a honeypot) is filled in is accepted but not sent.
"""

RECORD = "plone.contact_form_recipient"
