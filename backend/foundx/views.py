from datetime import timedelta

from django.db.models import Count
from django.db.models.functions import Coalesce
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.decorators import api_view
from rest_framework.exceptions import NotAuthenticated, PermissionDenied, ValidationError
from rest_framework.response import Response

from .models import Claim, Item

CONTENT_TYPES = {"jpg": "image/jpeg", "png": "image/png", "gif": "image/gif", "webp": "image/webp"}


def display_name(user):
    return user.get_full_name().strip() or user.get_username().split("@")[0]


def item_json(it, my_kind=None):
    return {
        "id": it.id,
        "kind": it.kind,
        "title": it.title,
        "description": it.description,
        "image_url": f"/api/foundx/items/{it.id}/image/" if it.image else None,
        "status": it.status,
        "date": it.display_date.isoformat(),
        "claim_count": getattr(it, "claim_count", it.claims.count()),
        "my_claim": my_kind,
    }


@api_view(["GET"])
def items(request):
    try:
        days = max(1, min(int(request.query_params.get("days", 60)), 365))
    except ValueError:
        raise ValidationError("days must be a number")
    qs = (
        Item.objects.annotate(when=Coalesce("source_date", "created_at"), claim_count=Count("claims"))
        .filter(when__gte=timezone.now() - timedelta(days=days))
        .order_by("status", "-when", "-id")[:200]          # open first, then returned; newest first
    )
    mine = {}
    if request.user.is_authenticated:
        mine = dict(Claim.objects.filter(user=request.user).values_list("item_id", "kind"))
    return Response({
        "is_staff": bool(request.user.is_authenticated and request.user.is_staff),
        "results": [item_json(i, mine.get(i.id)) for i in qs],
    })


@api_view(["PATCH", "DELETE"])
def item_detail(request, pk):
    if not request.user.is_authenticated:
        raise NotAuthenticated()
    if not request.user.is_staff:
        raise PermissionDenied("Staff only")
    it = get_object_or_404(Item, pk=pk)
    if request.method == "DELETE":
        it.delete()
        return Response(status=204)
    status = request.data.get("status")
    if status not in ("open", "returned"):
        raise ValidationError("status must be open or returned")
    it.status = status
    it.returned_at = timezone.now() if status == "returned" else None
    it.save()
    return Response(item_json(it))


@api_view(["GET"])
def image(request, pk):
    it = get_object_or_404(Item, pk=pk)
    if not it.image:
        raise Http404()
    try:
        fh = it.image.open("rb")
    except FileNotFoundError:
        raise Http404()
    ext = it.image.name.rsplit(".", 1)[-1].lower()
    resp = FileResponse(fh, content_type=CONTENT_TYPES.get(ext, "application/octet-stream"))
    resp["X-Content-Type-Options"] = "nosniff"
    resp["Content-Security-Policy"] = "sandbox; default-src 'none'"
    resp["Cache-Control"] = "public, max-age=86400"
    return resp


@api_view(["GET", "POST", "DELETE"])
def claims(request, pk):
    it = get_object_or_404(Item, pk=pk)
    user = request.user

    if request.method == "GET":                         # the public list: names only, never emails
        rows = it.claims.select_related("user")
        return Response({"results": [
            {
                "id": c.id,
                "name": display_name(c.user),
                "kind": c.kind,
                "note": c.note,
                "created_at": c.created_at.isoformat(),
                "mine": user.is_authenticated and c.user_id == user.id,
            }
            for c in rows
        ]})

    if not user.is_authenticated:
        raise NotAuthenticated()

    if request.method == "DELETE":
        Claim.objects.filter(item=it, user=user).delete()
        return Response(status=204)

    if it.status != "open":
        raise ValidationError("This item has already been returned")
    wanted = "claim" if it.kind == "found" else "found"      # found item -> 'mine'; lost item -> 'I found it'
    if request.data.get("kind", wanted) != wanted:
        raise ValidationError("Invalid response for this item")
    note = str(request.data.get("note") or "").strip()
    if len(note) > 200:
        raise ValidationError("Note is too long (max 200 characters)")
    if Claim.objects.filter(item=it, user=user).exists():
        raise ValidationError("You have already responded to this item")
    c = Claim.objects.create(item=it, user=user, kind=wanted, note=note)
    return Response({"id": c.id, "kind": c.kind}, status=201)
