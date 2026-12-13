from django.conf import settings
from django.db import models


class Club(models.Model):
    slug = models.SlugField(unique=True)
    name = models.CharField(max_length=100)
    website = models.URLField(blank=True)
    public_channel = models.CharField(max_length=100, blank=True)
    private_channel = models.CharField(max_length=100, blank=True)

    def __str__(self):
        return self.name


class Membership(models.Model):
    ROLES = [("member", "Member"), ("admin", "Club admin")]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    club = models.ForeignKey(Club, on_delete=models.CASCADE, related_name="memberships")
    role = models.CharField(max_length=10, choices=ROLES, default="member")

    class Meta:
        unique_together = ("user", "club")

    def __str__(self):
        return f"{self.user} - {self.club} ({self.role})"
