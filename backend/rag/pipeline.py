"""Mailbox -> filter -> extract -> Groq -> DRAFT updates. Safe to stop and re-run at any time."""
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime

from django.conf import settings
from django.db import IntegrityError, transaction
from django.utils import timezone as dj_timezone

from foundx import ingest as foundx_ingest

from . import extract, filters, mailbox, summarize
from .locking import sync_lock
from .models import ClubMailRule, EmailLog, MailState, Update
from .redact import redact

LOCK_PATH = settings.BASE_DIR / ".mail_sync.lock"
MAX_LLM_CHARS = 9000        # keeps one request small enough for free-tier token limits
MAX_AGE_DAYS = 365
EXPIRED_GRACE_DAYS = 30        # an event/deadline up to a month old still belongs in "last month"
IST = timezone(timedelta(hours=5, minutes=30))


@dataclass
class Stats:
    examined: int = 0
    skipped: int = 0
    ingested: int = 0
    drafts: int = 0
    failed: int = 0
    quota_stopped: bool = False
    last_uid: int = 0


def default_summarizer(subject, text):
    return summarize.summarize(subject, text)


def build_text(subject, body, atts):
    """One block of text for the model: body first, then each attachment."""
    parts = [f"Subject: {subject}", body]
    for a in atts:
        if a["text"]:
            parts.append(f"[Attachment {a['name']}]\n{a['text']}")
    return "\n\n".join(p for p in parts if p)[:MAX_LLM_CHARS]


def _log(uidv, uid, status, reason="", message_id="", clubs=""):
    EmailLog.objects.update_or_create(
        uidvalidity=uidv, uid=uid,
        defaults={"status": status, "reason": reason[:100], "message_id": message_id, "clubs": clubs},
    )


def _too_old(headers, now):
    try:
        sent = parsedate_to_datetime(str(headers.get("Date", "")))
        if sent.tzinfo is None:
            sent = sent.replace(tzinfo=timezone.utc)
        return now - sent > timedelta(days=MAX_AGE_DAYS)
    except (TypeError, ValueError):
        return False


def _sent_at(msg, now):
    try:
        sent = parsedate_to_datetime(str(msg.get("Date", "")))
        if sent.tzinfo is None:
            sent = sent.replace(tzinfo=timezone.utc)
        return min(sent, now)                  # never in the future
    except (TypeError, ValueError):
        return now


def _ingest(msg, uid, uidv, club_slugs, rules, summarizer, now):
    """Returns the number of drafts created. May raise QuotaExceeded."""
    message_id = str(msg.get("Message-ID") or "").strip()[:255] or f"uid-{uidv}-{uid}"
    subject = str(msg.get("Subject") or "").strip()[:300]

    body = extract.body_text(msg)
    atts = extract.attachments(msg)
    keep = {a for r in rules.values() for a in r.official_senders}
    text = redact(build_text(subject, body, atts), keep_emails=keep)

    result = summarizer(subject, text)
    if result is None:
        _log(uidv, uid, "skipped", "not worth publishing", message_id)
        return 0

    dates = [d for d in (result["event_at"], result["deadline_at"]) if d]
    if dates and max(dates) + timedelta(days=EXPIRED_GRACE_DAYS) < now:
        _log(uidv, uid, "skipped", "already expired", message_id)
        return 0

    sent_at = _sent_at(msg, now)
    made = []
    for slug in club_slugs:
        rule = ClubMailRule.objects.select_related("club").get(club__slug=slug)
        if result["importance"] < rule.min_importance:
            continue
        try:
            with transaction.atomic():
                Update.objects.create(
                    club=rule.club,
                    title=result["title"],
                    summary=result["summary"],
                    category=result["category"],
                    status="published" if rule.auto_publish else "draft",
                    published_at=sent_at if rule.auto_publish else None,
                    source_date=sent_at,
                    audience=rule.default_audience,
                    event_at=result["event_at"],
                    deadline_at=result["deadline_at"],
                    venue=result["venue"],
                    source_subject=subject,
                    source_message_id=message_id,
                    source_attachments=[a["name"] for a in atts],
                )
            made.append(slug)
        except IntegrityError:
            pass                                   # this email already made one for this club
    _log(uidv, uid, "ingested" if made else "skipped",
         "" if made else "below importance or duplicate", message_id, ",".join(made))
    return len(made)


def process(conn, uids, uidv, rules, *, max_summaries, dry_run, retry_failed,
            summarizer, now, out=print):
    stats = Stats()
    done_qs = EmailLog.objects.filter(uidvalidity=uidv)
    if retry_failed:
        done_qs = done_qs.exclude(status="failed")
    done = set(done_qs.values_list("uid", flat=True))
    rule_objs = {r.slug: r for r in rules}
    calls = 0

    for uid in sorted(uids):
        if uid in done:
            stats.last_uid = uid
            continue
        if calls >= max_summaries:
            break

        stats.examined += 1
        headers = mailbox.fetch_headers(conn, uid)
        if headers is None:
            if not dry_run:
                _log(uidv, uid, "failed", "message vanished")
            stats.failed += 1
            stats.last_uid = uid
            continue

        if foundx_ingest.accepts(headers):            # the lost-and-found mailbox -> FoundX, no Groq call
            if dry_run:
                out(f"uid {uid}: WOULD INGEST for FoundX - {str(headers.get('Subject') or '')[:80]}")
                stats.ingested += 1
            else:
                try:
                    full = mailbox.fetch_full(conn, uid)
                    if full is None:
                        raise RuntimeError("message vanished")
                    message_id, made = foundx_ingest.ingest(full, uid, uidv, now)
                    _log(uidv, uid, "ingested" if made else "skipped",
                         "" if made else "duplicate", message_id, "foundx")
                    stats.ingested += 1 if made else 0
                    stats.skipped += 0 if made else 1
                except Exception as exc:
                    _log(uidv, uid, "failed", exc.__class__.__name__)
                    stats.failed += 1
            stats.last_uid = uid
            continue

        decision = filters.decide(headers, rules)
        if decision.ok and _too_old(headers, now):
            decision = filters.Decision(False, [], "older than a year")

        if not decision.ok:
            if not dry_run:
                _log(uidv, uid, "skipped", decision.reason)
            else:
                out(f"uid {uid}: skipped ({decision.reason})")
            stats.skipped += 1
            stats.last_uid = uid
            continue

        if dry_run:
            subject = str(headers.get("Subject") or "")[:80]
            out(f"uid {uid}: WOULD INGEST for {','.join(decision.clubs)} - {subject}")
            stats.ingested += 1
            stats.last_uid = uid
            continue

        try:
            full = mailbox.fetch_full(conn, uid)
            if full is None:
                raise RuntimeError("message vanished")
            calls += 1
            made = _ingest(full, uid, uidv, decision.clubs, rule_objs, summarizer, now)
            stats.drafts += made
            stats.ingested += 1 if made else 0
            stats.skipped += 0 if made else 1
        except summarize.QuotaExceeded:
            stats.quota_stopped = True
            out("Groq limit reached - stopping. The next run continues from here.")
            break
        except Exception as exc:
            _log(uidv, uid, "failed", exc.__class__.__name__)
            stats.failed += 1
        stats.last_uid = uid
    return stats


def run_sync(*, days=None, max_summaries=30, dry_run=False, retry_failed=False,
             initial_days=7, summarizer=None, out=print):
    """days=None -> incremental sync.  days=N -> look back N days (backfill)."""
    summarizer = summarizer or default_summarizer
    now = dj_timezone.now()
    today = now.astimezone(IST).date()

    with sync_lock(LOCK_PATH):
        conn = None
        try:
            conn = mailbox.connect()
            uidv = mailbox.open_folder(conn)
            state = MailState.get()
            if state.uidvalidity != uidv:                  # mailbox was rebuilt: UIDs mean new things
                state.uidvalidity, state.last_uid = uidv, 0
                if not dry_run:
                    state.save()

            if days is not None:
                uids = mailbox.search_uids(conn, since_date=today - timedelta(days=days))
            elif state.last_uid == 0:
                uids = mailbox.search_uids(conn, since_date=today - timedelta(days=initial_days))
            else:
                uids = mailbox.search_uids(conn, since_uid=state.last_uid)

            rules = [r.to_rule() for r in ClubMailRule.objects.filter(enabled=True).select_related("club")]
            stats = process(conn, uids, uidv, rules, max_summaries=max_summaries, dry_run=dry_run,
                            retry_failed=retry_failed, summarizer=summarizer, now=now, out=out)

            if not dry_run:
                if days is None and stats.last_uid:
                    state.last_uid = max(state.last_uid, stats.last_uid)
                state.last_run_at, state.last_error = now, ""
                state.save()
            return stats
        except Exception as exc:
            if not dry_run:
                state = MailState.get()
                state.last_run_at, state.last_error = now, f"{exc.__class__.__name__}: {exc}"[:500]
                state.save()
            raise
        finally:
            if conn is not None:
                try:
                    conn.logout()
                except Exception:
                    pass
