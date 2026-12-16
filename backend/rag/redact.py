"""Removes personal contact details from text before it is stored or embedded."""
import re

EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
# Indian mobile numbers: 9876543210, 98765 43210, +91 98765-43210, 09876543210
PHONE = re.compile(r"(?<!\d)(?:\+91[\s-]?|0)?[6-9]\d{4}[\s-]?\d{5}(?!\d)")


def redact(text, keep_emails=()):
    keep = {e.lower() for e in keep_emails}

    def mail(m):
        return m.group(0) if m.group(0).lower() in keep else "[email removed]"

    text = EMAIL.sub(mail, text)
    return PHONE.sub("[phone removed]", text)
