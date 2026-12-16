from datetime import timedelta

from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils import timezone

from clubs.models import Club

CATEGORIES = [
    ("event", "Event"),
    ("deadline", "Deadline"),
    ("recruitment", "Recruitment"),
    ("announcement", "Announcement"),
    ("result", "Result"),
    ("opportunity", "Opportunity"),
]
STATUSES = [("draft", "Draft"), ("published", "Published"), ("rejected", "Rejected")]
AUDIENCES = [("public", "Public"), ("members", "Members only")]


class Update(models.Model):
    club = models.ForeignKey(Club, on_delete=models.CASCADE, related_name="updates")
    title = models.CharField(max_length=150)
    summary = models.TextField(max_length=1000)
    category = models.CharField(max_length=20, choices=CATEGORIES, default="announcement")
    status = models.CharField(max_length=10, choices=STATUSES, default="draft")
    audience = models.CharField(max_length=10, choices=AUDIENCES, default="public")

    event_at = models.DateTimeField(null=True, blank=True)
    deadline_at = models.DateTimeField(null=True, blank=True)
    venue = models.CharField(max_length=120, blank=True)
    pinned = models.BooleanField(default=False)
    expires_at = models.DateTimeField(null=True, blank=True)

    # filled in later by the email pipeline
    source_subject = models.CharField(max_length=300, blank=True)
    source_message_id = models.CharField(max_length=255, blank=True)
    source_attachments = models.JSONField(default=list, blank=True)
    source_date = models.DateTimeField(
        null=True, blank=True, help_text="When the email was sent. Used to order and window updates."
    )

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    published_at = models.DateTimeField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            # the same email can never create two updates for one club
            models.UniqueConstraint(
                fields=["club", "source_message_id"],
                condition=~Q(source_message_id=""),
                name="unique_update_per_email",
            )
        ]

    def save(self, *args, **kwargs):
        if self.status == "published" and self.published_at is None:
            self.published_at = timezone.now()
        if self.expires_at is None:
            dates = [d for d in (self.event_at, self.deadline_at) if d]
            if dates:
                self.expires_at = max(dates) + timedelta(days=1)
        super().save(*args, **kwargs)

    @property
    def display_date(self):
        return self.source_date or self.published_at or self.created_at

    def __str__(self):
        return f"{self.club.slug}: {self.title}"


# ---------------------------------------------------------------------------
# Email ingestion
# ---------------------------------------------------------------------------

def _lines(text):
    return [ln.strip() for ln in (text or "").splitlines() if ln.strip()]


class ClubMailRule(models.Model):
    """Which emails belong to a club. Edited in the Django admin."""

    club = models.OneToOneField(Club, on_delete=models.CASCADE, related_name="mail_rule")
    enabled = models.BooleanField(default=True)
    official_senders = models.TextField(
        blank=True, help_text="One exact address per line, e.g. robotics@iitj.ac.in"
    )
    list_ids = models.TextField(
        blank=True, help_text="Optional. One mailing-list id per line (the List-Id header)."
    )
    subject_keywords = models.TextField(
        blank=True, help_text="One per line. Empty = any subject. Otherwise one must appear."
    )
    blocked_keywords = models.TextField(
        blank=True, help_text="One per line. A subject containing any of these is dropped."
    )
    default_audience = models.CharField(max_length=10, choices=AUDIENCES, default="public")
    min_importance = models.PositiveSmallIntegerField(
        default=1, help_text="1 to 5. Drafts scored lower than this are not created."
    )
    auto_publish = models.BooleanField(
        default=False,
        help_text="Publish email updates straight away instead of leaving them as drafts to review.",
    )

    def to_rule(self):
        from . import filters
        return filters.ClubRule(
            slug=self.club.slug,
            official_senders={s.lower() for s in _lines(self.official_senders)},
            list_ids={s.lower() for s in _lines(self.list_ids)},
            subject_keywords=_lines(self.subject_keywords),
            blocked_keywords=_lines(self.blocked_keywords),
        )

    def __str__(self):
        return f"Mail rule for {self.club.slug}"


class MailState(models.Model):
    """One row: where the incremental sync stopped."""

    uidvalidity = models.BigIntegerField(default=0)
    last_uid = models.BigIntegerField(default=0)
    last_run_at = models.DateTimeField(null=True, blank=True)
    last_error = models.TextField(blank=True)

    @classmethod
    def get(cls):
        return cls.objects.get_or_create(pk=1)[0]


class EmailLog(models.Model):
    """One row per mailbox message we have dealt with. Makes every run safe to repeat.
    Rejected mail is stored as a bare UID plus a reason: no sender, subject or body."""

    STATUSES = [("ingested", "Ingested"), ("skipped", "Skipped"), ("failed", "Failed")]

    uidvalidity = models.BigIntegerField(default=0)
    uid = models.BigIntegerField()
    status = models.CharField(max_length=10, choices=STATUSES)
    reason = models.CharField(max_length=100, blank=True)
    message_id = models.CharField(max_length=255, blank=True)
    clubs = models.CharField(max_length=200, blank=True)
    processed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("uidvalidity", "uid")
        ordering = ["-processed_at"]
