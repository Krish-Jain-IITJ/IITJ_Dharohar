import os
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import Q
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.dateparse import parse_date
from rest_framework.decorators import api_view, permission_classes
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from clubs.models import Club, Membership
from .models import (
    CATEGORIES, FINISHED, PRIORITIES, SLA_DAYS, STATUSES,
    Attachment, CannedResponse, Tag, Ticket, TicketMessage,
)

User = get_user_model()

CATEGORY_KEYS = {k for k, _ in CATEGORIES}
PRIORITY_KEYS = {k for k, _ in PRIORITIES}
STATUS_KEYS = {k for k, _ in STATUSES}
STATUS_NAMES = dict(STATUSES)

MAX_FILE = 10 * 1024 * 1024
MAX_FILES = 5
IMAGE_TYPES = {
    ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
    ".gif": "image/gif", ".webp": "image/webp",
}
OTHER_EXT = {".pdf", ".txt", ".csv", ".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx", ".zip", ".mp4"}


# ---------- helpers ----------

def name_of(user):
    return (user.get_full_name() or user.username) if user else "Deleted user"


def is_club_admin(user, club):
    if user.is_superuser:
        return True
    return Membership.objects.filter(user=user, club=club, role="admin").exists()


def club_admins(club):
    return User.objects.filter(membership__club=club, membership__role="admin").distinct()


def get_list(data, key):
    if hasattr(data, "getlist"):
        return data.getlist(key)
    value = data.get(key, [])
    return value if isinstance(value, list) else [value]


def to_ids(values):
    out = []
    for v in values:
        if not str(v).isdigit():
            raise ValidationError("Invalid id")
        out.append(int(v))
    return out


def load_ticket(request, slug, pk):
    """Ticket lookup that enforces the privacy rules."""
    club = get_object_or_404(Club, slug=slug)
    ticket = get_object_or_404(Ticket, pk=pk, club=club)   # club-scoped
    admin = is_club_admin(request.user, club)
    if not (admin or ticket.creator_id == request.user.id):
        raise Http404()        # pretend it does not exist
    return club, ticket, admin


def check_files(files):
    if len(files) > MAX_FILES:
        raise ValidationError(f"At most {MAX_FILES} files")
    for f in files:
        ext = os.path.splitext(f.name)[1].lower()
        if ext not in IMAGE_TYPES and ext not in OTHER_EXT:
            raise ValidationError(f"File type not allowed: {f.name}")
        if f.size > MAX_FILE:
            raise ValidationError(f"{f.name} is larger than 10 MB")


def save_files(files, ticket, message, user):
    for f in files:
        Attachment.objects.create(
            ticket=ticket, message=message, uploaded_by=user, file=f,
            name=os.path.basename(f.name)[:200],
        )


def add_event(ticket, user, text):
    TicketMessage.objects.create(ticket=ticket, author=user, kind="event", body=text)


def attachment_json(a, slug):
    ext = os.path.splitext(a.name)[1].lower()
    return {
        "id": a.id,
        "name": a.name,
        "is_image": ext in IMAGE_TYPES,
        "url": f"/api/clubs/{slug}/tickets/{a.ticket_id}/attachments/{a.id}/",
    }


def ticket_json(t, slug, detail=False, admin_ids=None):
    data = {
        "id": t.id,
        "title": t.title,
        "category": t.category,
        "priority": t.priority,
        "status": t.status,
        "creator": name_of(t.creator),
        "creator_id": t.creator_id,
        "assignees": [{"id": u.id, "name": name_of(u)} for u in t.assignees.all()],
        "tags": [tag.name for tag in t.tags.all()],
        "created_at": t.created_at.isoformat(),
        "updated_at": t.updated_at.isoformat(),
        "due_at": t.due_at.isoformat() if t.due_at else None,
        "overdue": t.is_overdue,
    }
    if detail:
        admin_ids = admin_ids or set()
        data["description"] = t.description
        data["attachments"] = [
            attachment_json(a, slug) for a in t.attachments.all() if a.message_id is None
        ]
        data["messages"] = [
            {
                "id": m.id,
                "kind": m.kind,
                "author": name_of(m.author),
                "author_is_admin": m.author_id in admin_ids,
                "body": m.body,
                "created_at": m.created_at.isoformat(),
                "attachments": [attachment_json(a, slug) for a in m.attachments.all()],
            }
            for m in t.messages.all()
        ]
    return data


def apply_status(ticket, new_status, user):
    if new_status == ticket.status:
        return
    old = ticket.status
    ticket.status = new_status
    ticket.closed_at = timezone.now() if new_status in FINISHED else None
    ticket.save()
    add_event(ticket, user, f"Status changed: {STATUS_NAMES[old]} -> {STATUS_NAMES[new_status]}")


def apply_priority(ticket, new_priority, user):
    if new_priority == ticket.priority:
        return
    old = ticket.priority
    ticket.priority = new_priority
    ticket.due_at = ticket.created_at + timedelta(days=SLA_DAYS[new_priority])
    ticket.save()
    add_event(ticket, user, f"Priority changed: {old} -> {new_priority}")


def apply_assignees(ticket, club, ids, user):
    admins = {u.id: u for u in club_admins(club)}
    for i in ids:
        if i not in admins:
            raise ValidationError("You can only assign club admins")
    ticket.assignees.set(ids)
    names = ", ".join(name_of(admins[i]) for i in ids) or "nobody"
    add_event(ticket, user, f"Assigned to: {names}")


def apply_tags(ticket, club, names, user):
    clean = []
    for n in names:
        n = str(n).strip().lower()[:30]
        if n and n not in clean:
            clean.append(n)
    if len(clean) > 10:
        raise ValidationError("At most 10 tags")
    tags = [Tag.objects.get_or_create(club=club, name=n)[0] for n in clean]
    ticket.tags.set(tags)


# ---------- list + create ----------

@api_view(["GET", "POST"])
@permission_classes([IsAuthenticated])
def tickets(request, slug):
    club = get_object_or_404(Club, slug=slug)
    admin = is_club_admin(request.user, club)

    if request.method == "POST":
        return create_ticket(request, club)

    qs = Ticket.objects.filter(club=club)
    if not admin:
        qs = qs.filter(creator=request.user)          # members only see their own

    p = request.query_params
    if p.get("status"):
        qs = qs.filter(status=p["status"])
    if p.get("category"):
        qs = qs.filter(category=p["category"])
    if p.get("priority"):
        qs = qs.filter(priority=p["priority"])
    if p.get("assignee"):
        if p["assignee"] == "none":
            qs = qs.filter(assignees__isnull=True)
        elif p["assignee"].isdigit():
            qs = qs.filter(assignees__id=int(p["assignee"]))
    if p.get("tag"):
        qs = qs.filter(tags__name=p["tag"].lower())
    if p.get("from") and parse_date(p["from"]):
        qs = qs.filter(created_at__date__gte=parse_date(p["from"]))
    if p.get("to") and parse_date(p["to"]):
        qs = qs.filter(created_at__date__lte=parse_date(p["to"]))
    if p.get("overdue") == "1":
        qs = qs.filter(due_at__lt=timezone.now()).exclude(status__in=FINISHED)
    q = p.get("q", "").strip()
    if q:
        cond = Q(title__icontains=q) | Q(description__icontains=q)
        if q.lstrip("#").isdigit():
            cond |= Q(id=int(q.lstrip("#")))
        qs = qs.filter(cond)

    qs = (
        qs.distinct()
        .select_related("creator")
        .prefetch_related("assignees", "tags")
        .order_by("-updated_at")[:200]
    )
    return Response({"is_admin": admin, "results": [ticket_json(t, slug) for t in qs]})


def create_ticket(request, club):
    d = request.data
    title = str(d.get("title", "")).strip()
    description = str(d.get("description", "")).strip()
    category = d.get("category") or "other"
    priority = d.get("priority") or "medium"

    if not (3 <= len(title) <= 150):
        raise ValidationError("Title must be 3 to 150 characters")
    if not (10 <= len(description) <= 4000):
        raise ValidationError("Description must be 10 to 4000 characters")
    if category not in CATEGORY_KEYS:
        raise ValidationError("Invalid category")
    if priority not in PRIORITY_KEYS:
        raise ValidationError("Invalid priority")

    admins = {u.id: u for u in club_admins(club)}
    ids = to_ids(get_list(d, "assignees"))
    if admins and not (1 <= len(ids) <= 2):
        raise ValidationError("Tag one or two club admins")
    if any(i not in admins for i in ids):
        raise ValidationError("You can only tag club admins")

    files = request.FILES.getlist("files")
    check_files(files)

    with transaction.atomic():
        ticket = Ticket.objects.create(
            club=club, creator=request.user, title=title, description=description,
            category=category, priority=priority,
        )
        ticket.assignees.set(ids)
        save_files(files, ticket, None, request.user)
    return Response({"id": ticket.id}, status=201)


# ---------- detail + update ----------

@api_view(["GET", "PATCH"])
@permission_classes([IsAuthenticated])
def ticket_detail(request, slug, pk):
    club, ticket, admin = load_ticket(request, slug, pk)

    if request.method == "PATCH":
        d = request.data
        with transaction.atomic():
            if admin:
                if "status" in d:
                    if d["status"] not in STATUS_KEYS:
                        raise ValidationError("Invalid status")
                    apply_status(ticket, d["status"], request.user)
                if "priority" in d:
                    if d["priority"] not in PRIORITY_KEYS:
                        raise ValidationError("Invalid priority")
                    apply_priority(ticket, d["priority"], request.user)
                if "category" in d:
                    if d["category"] not in CATEGORY_KEYS:
                        raise ValidationError("Invalid category")
                    ticket.category = d["category"]
                    ticket.save()
                if "assignees" in d:
                    apply_assignees(ticket, club, to_ids(get_list(d, "assignees")), request.user)
                if "tags" in d:
                    apply_tags(ticket, club, get_list(d, "tags"), request.user)
            else:
                # the person who raised it may only reopen or close it
                if set(d.keys()) - {"status"}:
                    raise PermissionDenied("Only admins can change that")
                new = d.get("status")
                allowed = (
                    (new == "reopened" and ticket.status in ("resolved", "closed"))
                    or (new == "closed" and ticket.status == "resolved")
                )
                if not allowed:
                    raise PermissionDenied("That status change is not allowed")
                apply_status(ticket, new, request.user)
        ticket.refresh_from_db()

    admin_ids = set(club_admins(club).values_list("id", flat=True))
    return Response({
        "is_admin": admin,
        "ticket": ticket_json(ticket, slug, detail=True, admin_ids=admin_ids),
    })


# ---------- replies ----------

@api_view(["POST"])
@permission_classes([IsAuthenticated])
def ticket_reply(request, slug, pk):
    club, ticket, admin = load_ticket(request, slug, pk)
    if not admin and ticket.status in ("closed", "rejected"):
        raise ValidationError("This ticket is closed. Reopen it to reply.")

    body = str(request.data.get("body", "")).strip()
    files = request.FILES.getlist("files")
    if not body and not files:
        raise ValidationError("Write a message or attach a file")
    if len(body) > 4000:
        raise ValidationError("Message too long")
    check_files(files)

    with transaction.atomic():
        msg = TicketMessage.objects.create(ticket=ticket, author=request.user, body=body)
        save_files(files, ticket, msg, request.user)
        ticket.save(update_fields=["updated_at"])
    return Response({"id": msg.id}, status=201)


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def attachment(request, slug, pk, att_id):
    club, ticket, admin = load_ticket(request, slug, pk)
    att = get_object_or_404(Attachment, pk=att_id, ticket=ticket)
    ext = os.path.splitext(att.name)[1].lower()
    image_type = IMAGE_TYPES.get(ext)
    try:
        handle = att.file.open("rb")
    except FileNotFoundError:
        raise Http404()
    resp = FileResponse(
        handle,
        content_type=image_type or "application/octet-stream",
        as_attachment=image_type is None,
        filename=att.name,
    )
    resp["Content-Security-Policy"] = "sandbox"
    resp["X-Content-Type-Options"] = "nosniff"
    resp["Cache-Control"] = "private"
    return resp


# ---------- admin only: stats, bulk, canned ----------

def require_admin(request, slug):
    club = get_object_or_404(Club, slug=slug)
    if not is_club_admin(request.user, club):
        raise PermissionDenied("Club admins only")
    return club


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def club_admin_list(request, slug):
    club = get_object_or_404(Club, slug=slug)
    return Response([{"id": u.id, "name": name_of(u)} for u in club_admins(club)])


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def stats(request, slug):
    club = require_admin(request, slug)
    qs = Ticket.objects.filter(club=club)
    by_status = {key: qs.filter(status=key).count() for key, _ in STATUSES}
    overdue = qs.filter(due_at__lt=timezone.now()).exclude(status__in=FINISHED).count()
    return Response({
        "open": sum(v for k, v in by_status.items() if k not in FINISHED),
        "resolved": by_status["resolved"] + by_status["closed"],
        "overdue": overdue,
        "total": qs.count(),
        "by_status": by_status,
        "tags": list(Tag.objects.filter(club=club).values_list("name", flat=True)),
    })


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def bulk(request, slug):
    club = require_admin(request, slug)
    ids = to_ids(get_list(request.data, "ids"))
    action = request.data.get("action")
    value = request.data.get("value")
    if not ids or len(ids) > 200:
        raise ValidationError("Select 1 to 200 tickets")

    qs = Ticket.objects.filter(club=club, id__in=ids)    # other clubs' tickets are ignored
    count = 0
    with transaction.atomic():
        for t in qs:
            if action == "close":
                apply_status(t, "closed", request.user)
            elif action == "status":
                if value not in STATUS_KEYS:
                    raise ValidationError("Invalid status")
                apply_status(t, value, request.user)
            elif action == "priority":
                if value not in PRIORITY_KEYS:
                    raise ValidationError("Invalid priority")
                apply_priority(t, value, request.user)
            elif action == "assign":
                apply_assignees(t, club, to_ids(value if isinstance(value, list) else [value]), request.user)
            else:
                raise ValidationError("Unknown action")
            count += 1
    return Response({"updated": count})


@api_view(["GET", "POST"])
@permission_classes([IsAuthenticated])
def canned(request, slug):
    club = require_admin(request, slug)
    if request.method == "POST":
        title = str(request.data.get("title", "")).strip()
        body = str(request.data.get("body", "")).strip()
        if not title or not body or len(title) > 80 or len(body) > 2000:
            raise ValidationError("Title (max 80) and text (max 2000) are required")
        c = CannedResponse.objects.create(club=club, title=title, body=body)
        return Response({"id": c.id, "title": c.title, "body": c.body}, status=201)
    items = CannedResponse.objects.filter(club=club).order_by("title")
    return Response([{"id": c.id, "title": c.title, "body": c.body} for c in items])


@api_view(["DELETE"])
@permission_classes([IsAuthenticated])
def canned_delete(request, slug, pk):
    club = require_admin(request, slug)
    get_object_or_404(CannedResponse, pk=pk, club=club).delete()
    return Response(status=204)
