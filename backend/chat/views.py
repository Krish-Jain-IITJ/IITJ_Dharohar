from django.http import Http404
from django.shortcuts import get_object_or_404
from django.views.decorators.csrf import ensure_csrf_cookie
from rest_framework.decorators import api_view
from rest_framework.exceptions import NotAuthenticated, PermissionDenied, ValidationError
from rest_framework.response import Response

from clubs.models import Club, Membership
from . import zulip_service


def resolve_channel(request, slug, visibility, writing):
    club = get_object_or_404(Club, slug=slug)

    if visibility == "public":
        channel = club.public_channel
        if writing and not request.user.is_authenticated:
            raise NotAuthenticated()
    elif visibility == "private":
        channel = club.private_channel
        if not request.user.is_authenticated:
            raise NotAuthenticated()
        is_member = Membership.objects.filter(user=request.user, club=club).exists()
        if not (is_member or request.user.is_staff):
            raise PermissionDenied("Members only")
    else:
        raise Http404()

    if not channel:
        raise Http404()
    return channel


@api_view(["GET", "POST"])
def messages(request, slug, visibility):
    writing = request.method == "POST"
    channel = resolve_channel(request, slug, visibility, writing)

    if writing:
        text = str(request.data.get("text", "")).strip()
        if not text or len(text) > 1000:
            raise ValidationError("Message must be 1 to 1000 characters")
        name = request.user.get_full_name() or request.user.username
        zulip_service.post_message(channel, name, text)
        return Response({"ok": True}, status=201)

    return Response(zulip_service.get_messages(channel))


@ensure_csrf_cookie
@api_view(["GET"])
def csrf(request):
    return Response({"ok": True})


@api_view(["GET"])
def me(request):
    if not request.user.is_authenticated:
        return Response({"authenticated": False, "clubs": []})
    clubs = list(
        Membership.objects.filter(user=request.user).values_list("club__slug", flat=True)
    )
    return Response({
        "authenticated": True,
        "name": request.user.get_full_name() or request.user.username,
        "clubs": clubs,
        "staff": request.user.is_staff,
    })
