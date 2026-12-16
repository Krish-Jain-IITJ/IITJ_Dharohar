"""
Decides, from email HEADERS ONLY, whether a message may be ingested and for
which club(s). Rejected mail is never downloaded or stored.

Rules (all must pass):
  1. exactly one sender, and its domain is iitj.ac.in (or a subdomain of it)
  2. not an auto-reply, and not failing Gmail's sender authentication
  3. sender is NOT a personal address (roll-number pattern), unless an admin
     listed that exact address as official for a club
  4. the mail qualifies for a club, either because
       a) the sender is in that club's official_senders (exact addresses), or
       b) it was posted to one of that club's list_ids (opt-in, empty by default)
  5. the club's subject keyword rules (if any) agree
"""
import re
from dataclasses import dataclass, field
from email.header import decode_header, make_header
from email.utils import getaddresses

ALLOWED_DOMAIN = "iitj.ac.in"

# Student ids such as b23cs1010, m22mc001, p21ee003.
# THIS IS A GUESS at IITJ's format - check real addresses and adjust.
PERSONAL_LOCALPART = re.compile(r"^[a-z]{1,2}\d{2}[a-z]{2,4}\d{2,4}$", re.I)


@dataclass
class ClubRule:
    slug: str
    official_senders: set = field(default_factory=set)   # exact, lowercase addresses
    list_ids: set = field(default_factory=set)           # lowercase List-Id values
    subject_keywords: list = field(default_factory=list)  # empty = accept any subject
    blocked_keywords: list = field(default_factory=list)


@dataclass
class Decision:
    ok: bool
    clubs: list
    reason: str


def _reject(reason):
    return Decision(False, [], reason)


def _text(value):
    try:
        return str(make_header(decode_header(str(value or ""))))
    except Exception:
        return str(value or "")


def sender_address(msg):
    """Return the one From address (lowercase) or None."""
    pairs = getaddresses(msg.get_all("From", []))
    addrs = {a.strip().lower() for _, a in pairs if a.strip()}
    if len(addrs) != 1:
        return None
    addr = addrs.pop()
    if addr.count("@") != 1 or any(c.isspace() for c in addr):
        return None
    return addr


def in_allowed_domain(addr):
    domain = addr.rsplit("@", 1)[1]
    return domain == ALLOWED_DOMAIN or domain.endswith("." + ALLOWED_DOMAIN)


def is_personal(addr):
    return bool(PERSONAL_LOCALPART.match(addr.split("@", 1)[0]))


def list_id(msg):
    raw = " ".join(str(msg.get("List-Id", "")).split())
    m = re.search(r"<([^>]+)>", raw)
    return (m.group(1) if m else raw).strip().lower()


def auth_failed(msg):
    """Best effort: trust only the topmost header added by Google's own server."""
    for h in msg.get_all("Authentication-Results", []):
        h = " ".join(str(h).split()).lower()
        if h.startswith("mx.google.com"):
            if re.search(r"\bdmarc=fail\b", h):
                return True
            if re.search(r"\bspf=(fail|softfail)\b", h) and not re.search(r"\bdkim=pass\b", h):
                return True
            return False
    return False        # header missing: cannot tell, other rules still apply


def decide(msg, rules):
    """msg: an email.message.Message (headers are enough). rules: list[ClubRule]."""
    addr = sender_address(msg)
    if not addr:
        return _reject("no single valid sender")
    if not in_allowed_domain(addr):
        return _reject("sender domain not allowed")
    if str(msg.get("Auto-Submitted", "no")).strip().lower().startswith("auto-replied"):
        return _reject("auto reply")
    if auth_failed(msg):
        return _reject("sender authentication failed")

    explicitly_official = any(addr in r.official_senders for r in rules)
    if is_personal(addr) and not explicitly_official:
        return _reject("personal address")

    lid = list_id(msg)
    subject = _text(msg.get("Subject")).lower()

    matched = []
    for r in rules:
        qualifies = addr in r.official_senders or (lid and lid in r.list_ids)
        if not qualifies:
            continue
        if any(k.lower() in subject for k in r.blocked_keywords):
            continue
        if r.subject_keywords and not any(k.lower() in subject for k in r.subject_keywords):
            continue
        matched.append(r.slug)

    if not matched:
        return _reject("no club rule matched")
    return Decision(True, matched, "ok")
