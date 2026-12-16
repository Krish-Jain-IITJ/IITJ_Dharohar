"""Lost-and-found mail -> FoundX items. No AI involved: subject = title, body = description."""
import os
import re
from email.utils import parsedate_to_datetime
from datetime import timezone

from django.core.files.base import ContentFile
from django.db import IntegrityError, transaction

from rag import extract, filters
from rag.redact import redact
from .models import Item

MAX_IMAGE_BYTES = 5 * 1024 * 1024
MIN_IMAGE_BYTES = 4 * 1024           # skip tracking pixels and tiny icons
PREFIX = re.compile(r"^\s*(re|fwd?|fw)\s*:\s*|^\s*\[[^\]]*lost[^\]]*\]\s*", re.I)


def sender():
    return os.environ.get("FOUNDX_SENDER", "lost_found@iitj.ac.in").strip().lower()


def accepts(headers):
    """True only for the one official lost-and-found address."""
    addr = filters.sender_address(headers)
    if not addr or addr != sender() or not filters.in_allowed_domain(addr):
        return False
    if str(headers.get("Auto-Submitted", "no")).strip().lower().startswith("auto-replied"):
        return False
    return not filters.auth_failed(headers)


def clean_title(subject):
    title = " ".join(str(subject or "").split())
    while True:
        new = PREFIX.sub("", title)
        if new == title:
            break
        title = new
    return title.strip(" -:")[:150] or "Untitled item"


def kind_of(subject):
    s = str(subject or "").lower()
    return "lost" if ("lost" in s and "found" not in s) else "found"


def sniff(data):
    """Image type from the file's own bytes (the file name and Content-Type can lie)."""
    if data[:3] == b"\xff\xd8\xff":
        return "jpg"
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return "png"
    if data[:4] == b"GIF8":
        return "gif"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "webp"
    return None


def best_image(msg):
    """The largest real photo in the mail (attached or pasted inline), as (bytes, ext)."""
    best = None
    for part in msg.walk():
        if part.get_content_maintype() != "image":
            continue
        try:
            data = part.get_payload(decode=True) or b""
        except Exception:
            continue
        ext = sniff(data)
        if not ext or not (MIN_IMAGE_BYTES <= len(data) <= MAX_IMAGE_BYTES):
            continue
        if best is None or len(data) > len(best[0]):
            best = (data, ext)
    return best


def sent_at(msg, now):
    try:
        d = parsedate_to_datetime(str(msg.get("Date", "")))
        if d.tzinfo is None:
            d = d.replace(tzinfo=timezone.utc)
        return min(d, now)
    except (TypeError, ValueError):
        return now


def ingest(msg, uid, uidv, now):
    """Returns (message_id, created)."""
    message_id = str(msg.get("Message-ID") or "").strip()[:255] or f"uid-{uidv}-{uid}"
    subject = str(msg.get("Subject") or "").strip()
    description = redact(extract.body_text(msg))[:1200]
    found = best_image(msg)
    try:
        with transaction.atomic():
            item = Item.objects.create(
                kind=kind_of(subject),
                title=clean_title(subject),
                description=description,
                source_subject=subject[:300],
                source_message_id=message_id,
                source_date=sent_at(msg, now),
            )
    except IntegrityError:
        return message_id, False                 # this email already made an item
    if found:
        data, ext = found
        item.image.save(f"photo.{ext}", ContentFile(data), save=True)
    return message_id, True
