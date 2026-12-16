"""Thin IMAP helper. Read-only: it never marks, moves or deletes mail."""
import email
import imaplib
import os
from email import policy

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
HEADER_FIELDS = (
    "FROM SENDER SUBJECT DATE MESSAGE-ID LIST-ID LIST-UNSUBSCRIBE LIST-POST "
    "PRECEDENCE AUTO-SUBMITTED AUTHENTICATION-RESULTS"
)


def connect():
    host = os.environ.get("IMAP_HOST", "imap.gmail.com")
    conn = imaplib.IMAP4_SSL(host, int(os.environ.get("IMAP_PORT", "993")), timeout=60)
    conn.login(os.environ["IMAP_USER"], os.environ["IMAP_PASSWORD"])
    return conn


def open_folder(conn, folder=None):
    """Open read-only and return the folder's UIDVALIDITY."""
    typ, _ = conn.select(folder or os.environ.get("IMAP_FOLDER", "INBOX"), readonly=True)
    if typ != "OK":
        raise RuntimeError("Could not open the mail folder")
    _, data = conn.response("UIDVALIDITY")
    return int(data[0]) if data and data[0] else 0


def imap_date(d):
    return f"{d.day:02d}-{MONTHS[d.month - 1]}-{d.year}"      # never locale dependent


def search_uids(conn, since_uid=None, since_date=None):
    if since_date is not None:
        criteria = f"SINCE {imap_date(since_date)}"
    else:
        criteria = f"UID {int(since_uid) + 1}:*"
    typ, data = conn.uid("SEARCH", None, criteria)
    if typ != "OK" or not data or not data[0]:
        return []
    uids = sorted(int(x) for x in data[0].split())
    if since_uid is not None:
        uids = [u for u in uids if u > since_uid]     # "N:*" always returns the last message
    return uids


def fetch_headers(conn, uid):
    typ, data = conn.uid("FETCH", str(uid), f"(BODY.PEEK[HEADER.FIELDS ({HEADER_FIELDS})])")
    if typ != "OK" or not data or not isinstance(data[0], tuple):
        return None
    return email.message_from_bytes(data[0][1])


def fetch_full(conn, uid):
    typ, data = conn.uid("FETCH", str(uid), "(BODY.PEEK[])")
    if typ != "OK" or not data or not isinstance(data[0], tuple):
        return None
    return email.message_from_bytes(data[0][1], policy=policy.default)
