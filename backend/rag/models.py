def __lines(text):
    return [ln.strip() for ln in (text or "").splitlines() if ln.strip()]
class ClubMailRule(models.Model):
    club = models.OneToOneField(Club, on_delete=models.CASCADE, related_name="mail_rule")
    enabled = models.BooleanField(default=True)
    official_senders = models.TextField(blank=True, help_text="One exact address per line, e.g. robotics@iitj.ac.in")
    list_ids = models.TextField(blank=True, help_text="Optional. One mailing-list id per line (the List-Id header).")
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
    def  to_rule(self):
      from . import filters
      return filters.ClubRule(
         slug = self.club.slug,
         official_senders = {s.lower() for s in __lines(self.official_senders)},
         list_ids = {s.lower() for s in __lines(self.list_ids)},
         subject_keywords = __lines(self.subject_keywords),
         blocked_keywords = __lines(self.blocked_keywords),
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