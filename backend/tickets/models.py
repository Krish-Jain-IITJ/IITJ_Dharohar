from datetime import timedelta

from django.conf import settings
from django.db import models
from django.utils import timezone

from clubs.models import Club

CATEGORIES = [
    ("bug", "Bug / problem"),
    ("suggestion", "Suggestion"),
    ("event", "Event issue"),
    ("membership", "Membership"),
    ("other", "Other"),
]
PRIORITIES = [("low", "Low"), ("medium", "Medium"), ("high", "High"), ("urgent", "Urgent")]
STATUSES = [
    ("open", "Open"),
    ("in_review", "In Review"),
    ("in_progress", "In Progress"),
    ("resolved", "Resolved"),
    ("closed", "Closed"),
    ("rejected", "Rejected"),
    ("reopened", "Reopened"),
]
FINISHED = ["resolved", "closed", "rejected"]          # no longer needs attention
SLA_DAYS = {"low": 14, "medium": 7, "high": 3, "urgent": 1}  # days until "overdue"


class Tag(models.Model):
    club = models.ForeignKey(Club, on_delete=models.CASCADE, related_name="ticket_tags")
    name = models.CharField(max_length=30)

    class Meta:
        unique_together = ("club", "name")

    def __str__(self):
        return self.name


class Ticket(models.Model):
    club = models.ForeignKey(Club, on_delete=models.CASCADE, related_name="tickets")
    creator = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="tickets_created"
    )
    title = models.CharField(max_length=150)
    description = models.TextField(max_length=4000)
    category = models.CharField(max_length=20, choices=CATEGORIES, default="other")
    priority = models.CharField(max_length=10, choices=PRIORITIES, default="medium")
    status = models.CharField(max_length=15, choices=STATUSES, default="open")
    assignees = models.ManyToManyField(
        settings.AUTH_USER_MODEL, related_name="tickets_assigned", blank=True
    )
    tags = models.ManyToManyField(Tag, related_name="tickets", blank=True)
    due_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    closed_at = models.DateTimeField(null=True, blank=True)

    def save(self, *args, **kwargs):
        if self.due_at is None:
            self.due_at = timezone.now() + timedelta(days=SLA_DAYS[self.priority])
        super().save(*args, **kwargs)

    @property
    def is_overdue(self):
        return (
            self.status not in FINISHED
            and self.due_at is not None
            and self.due_at < timezone.now()
        )

    def __str__(self):
        return f"#{self.pk} {self.title}"


class TicketMessage(models.Model):
    ticket = models.ForeignKey(Ticket, on_delete=models.CASCADE, related_name="messages")
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="+"
    )
    kind = models.CharField(max_length=10, default="message")  # "message" or "event"
    body = models.TextField(max_length=4000, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at", "id"]


def attachment_path(instance, filename):
    return f"tickets/{instance.ticket_id}/{filename}"


class Attachment(models.Model):
    ticket = models.ForeignKey(Ticket, on_delete=models.CASCADE, related_name="attachments")
    message = models.ForeignKey(
        TicketMessage, on_delete=models.CASCADE, null=True, blank=True, related_name="attachments"
    )
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="+"
    )
    file = models.FileField(upload_to=attachment_path)
    name = models.CharField(max_length=200)
    created_at = models.DateTimeField(auto_now_add=True)


class CannedResponse(models.Model):
    club = models.ForeignKey(Club, on_delete=models.CASCADE, related_name="canned_responses")
    title = models.CharField(max_length=80)
    body = models.TextField(max_length=2000)

    def __str__(self):
        return self.title
