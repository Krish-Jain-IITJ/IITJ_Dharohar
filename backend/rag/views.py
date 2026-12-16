from datetime import timedelta, timezone as dt_timezone

from django.db.models import Q
from django.db.models.functions import Coalesce
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from rest_framework.decorators import api_view
from rest_framework.exceptions import NotAuthenticated, PermissionDenied, ValidationError
from rest_framework.response import Response

from clubs.models import Club, Membership
from tickets.views import is_club_admin
from .models import AUDIENCES, CATEGORIES, STATUSES, Update

CATEGORY_KEYS = {k for k, _ in CATEGORIES}
STATUS_KEYS = {k for k, _ in STATUSES}
AUDIENCE_KEYS = {k for k, _ in AUDIENCES}
IST = dt_timezone(timedelta(hours=5, minutes=30))     # India has no daylight saving


def clean_dt(value, label):
    if value in (None, ""):
        return None
    try:
        dt = parse_datetime(str(value))
    except ValueError:
        dt = None
    if dt is None:
        raise ValidationError(f"{label}: invalid date/time")
    if timezone.is_naive(dt):
        dt = dt.replace(tzinfo=IST)
    return dt


def as_bool(value):
    return value is True or str(value).lower() in ("1", "true", "yes", "on")


def update_json(u):
    return {
        "id": u.id,
        "title": u.title,
        "summary": u.summary,
        "category": u.category,
        "status": u.status,
        "audience": u.audience,
        "event_at": u.event_at.isoformat() if u.event_at else None,
        "deadline_at": u.deadline_at.isoformat() if u.deadline_at else None,
        "venue": u.venue,
        "pinned": u.pinned,
        "expires_at": u.expires_at.isoformat() if u.expires_at else None,
        "source_subject": u.source_subject,
        "source_attachments": u.source_attachments,
        "date": u.display_date.isoformat(),
        "created_at": u.created_at.isoformat(),
        "published_at": u.published_at.isoformat() if u.published_at else None,
    }


def apply_fields(u, d, creating):
    if creating or "title" in d:
        title = str(d.get("title", "")).strip()
        if not (3 <= len(title) <= 150):
            raise ValidationError("Title must be 3 to 150 characters")
        u.title = title
    if creating or "summary" in d:
        summary = str(d.get("summary", "")).strip()
        if not (5 <= len(summary) <= 1000):
            raise ValidationError("Summary must be 5 to 1000 characters")
        u.summary = summary
    for key, allowed in (("category", CATEGORY_KEYS), ("status", STATUS_KEYS), ("audience", AUDIENCE_KEYS)):
        if key in d:
            if d[key] not in allowed:
                raise ValidationError(f"Invalid {key}")
            setattr(u, key, d[key])
    if "venue" in d:
        venue = str(d.get("venue") or "").strip()
        if len(venue) > 120:
            raise ValidationError("Venue too long")
        u.venue = venue
    if "pinned" in d:
        u.pinned = as_bool(d["pinned"])

    dates_changed = False
    for key in ("event_at", "deadline_at"):
        if key in d:
            setattr(u, key, clean_dt(d[key], key))
            dates_changed = True
    if "expires_at" in d:
        u.expires_at = clean_dt(d["expires_at"], "expires_at")
    elif dates_changed:
        u.expires_at = None          # let save() work it out from the new dates


@api_view(["GET", "POST"])
def updates(request, slug):
    club = get_object_or_404(Club, slug=slug)
    user = request.user
    admin = user.is_authenticated and is_club_admin(user, club)

    if request.method == "POST":
        if not user.is_authenticated:
            raise NotAuthenticated()
        if not admin:
            raise PermissionDenied("Club admins only")
        u = Update(club=club, created_by=user, status="published")
        apply_fields(u, request.data, creating=True)
        u.save()
        return Response(update_json(u), status=201)

    status = request.query_params.get("status", "published")
    if status != "published" and not admin:
        raise PermissionDenied("Club admins only")
    if status not in STATUS_KEYS and status != "all":
        raise ValidationError("Invalid status")

    qs = club.updates.all()
    if status != "all":
        qs = qs.filter(status=status)

    if not admin:
        is_member = user.is_authenticated and Membership.objects.filter(user=user, club=club).exists()
        if not is_member:
            qs = qs.filter(audience="public")

    qs = qs.annotate(when=Coalesce("source_date", "published_at", "created_at"))
    order = ("-pinned", "-when", "-id")
    days = request.query_params.get("days")

    if status == "published" and days:
        # "last N days" mode: everything dated inside the window, newest first.
        try:
            days = max(1, min(int(days), 365))
        except ValueError:
            raise ValidationError("days must be a number")
        recent = qs.filter(when__gte=timezone.now() - timedelta(days=days))
        if request.query_params.get("keep_latest") == "1" and not recent.exists():
            rows = list(qs.order_by("-when", "-id")[:1])   # nothing recent: newest one, however old
        else:
            rows = list(recent.order_by(*order)[:200])
    else:
        if status == "published" and request.query_params.get("include_expired") != "1":
            qs = qs.filter(Q(expires_at__isnull=True) | Q(expires_at__gt=timezone.now()))
        rows = list(qs.order_by(*order)[:100])

    return Response({
        "is_admin": admin,
        "draft_count": club.updates.filter(status="draft").count() if admin else 0,
        "results": [update_json(u) for u in rows],
    })


@api_view(["PATCH", "DELETE"])
def update_detail(request, slug, pk):
    club = get_object_or_404(Club, slug=slug)
    if not request.user.is_authenticated:
        raise NotAuthenticated()
    if not is_club_admin(request.user, club):
        raise PermissionDenied("Club admins only")
    u = get_object_or_404(Update, pk=pk, club=club)      # scoped to this club

    if request.method == "DELETE":
        u.delete()
        return Response(status=204)

    apply_fields(u, request.data, creating=False)
    u.save()
    return Response(update_json(u))
