import uuid

from django.conf import settings
from django.db import models
from django.db.models import Q


def image_path(instance, filename):
    ext = filename.rsplit(".", 1)[-1].lower()
    return f"foundx/{uuid.uuid4().hex}.{ext}"       # never trust the sender's file name


class Item(models.Model):
    KINDS = [("found", "Found"), ("lost", "Lost")]
    STATUSES = [("open", "Open"), ("returned", "Returned")]

    kind = models.CharField(max_length=5, choices=KINDS, default="found")
    title = models.CharField(max_length=150)
    description = models.TextField(max_length=1500, blank=True)
    image = models.FileField(upload_to=image_path, blank=True)
    status = models.CharField(max_length=10, choices=STATUSES, default="open")

    source_subject = models.CharField(max_length=300, blank=True)
    source_message_id = models.CharField(max_length=255, blank=True)
    source_date = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    returned_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["source_message_id"], condition=~Q(source_message_id=""),
                name="unique_foundx_item_per_email",
            )
        ]

    @property
    def display_date(self):
        return self.source_date or self.created_at

    def __str__(self):
        return f"{self.kind}: {self.title}"


class Claim(models.Model):
    """Someone says 'this is mine' (on a found item) or 'I found this' (on a lost item)."""

    KINDS = [("claim", "This is mine"), ("found", "I found this")]

    item = models.ForeignKey(Item, on_delete=models.CASCADE, related_name="claims")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+")
    kind = models.CharField(max_length=5, choices=KINDS)
    note = models.CharField(max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("item", "user")
        ordering = ["created_at"]
