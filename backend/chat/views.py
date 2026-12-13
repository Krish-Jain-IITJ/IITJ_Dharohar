from django.http import Http404
from django.shortcuts import get_object_or_404
from django.views.decorators.csrf import ensure_csrf_cookie
from rest_framework.decorators import api_view
from rest_framework.exceptions import NotAuthenticated, PermissionDenied, ValidationError
from rest_framework.response import Response
import os
import requests
from django.http import StreamingHttpResponse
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
MAX_UPLOAD = 10 * 1024 * 1024  # 10 MB
@api_view(["POST"])
def upload(request, slug, visibility):
    resolve_channel(request, slug, visibility, writing=True)
    f = request.FILES.get("file")
    if not f:
        raise ValidationError("No file")
    if f.size > MAX_UPLOAD:
        raise ValidationError("File too large (max 10 MB)")
    url = zulip_service.upload(f)
    name = f.name.replace("[", "").replace("]", "")
    return Response({"markdown": f"[{name}]({url})"})

MAX_UPLOAD = 10 * 1024 * 1024  # 10 MB


@api_view(["POST"])
def upload(request, slug, visibility):
    resolve_channel(request, slug, visibility, writing=True)
    f = request.FILES.get("file")
    if not f:
        raise ValidationError("No file")
    if f.size > MAX_UPLOAD:
        raise ValidationError("File too large (max 10 MB)")
    url = zulip_service.upload(f)
    name = f.name.replace("[", "").replace("]", "")
    return Response({"markdown": f"[{name}]({url})"})


@api_view(["GET"])
def file(request, slug, visibility):
    channel = resolve_channel(request, slug, visibility, writing=False)
    path = request.query_params.get("path", "")
    if not path.startswith("/user_uploads/") or ".." in path:
        raise Http404()

    # only serve files that really appear in this chat
    recent = zulip_service.get_messages(channel, limit=200)
    if not any(path in m["content"] for m in recent):
        raise PermissionDenied("File not in this chat")

    r = requests.get(
        os.environ["ZULIP_SITE"] + path,
        auth=(os.environ["ZULIP_EMAIL"], os.environ["ZULIP_API_KEY"]),
        stream=True,
        timeout=15,
    )
    if r.status_code != 200:
        raise Http404()

    ctype = r.headers.get("Content-Type", "application/octet-stream")
    resp = StreamingHttpResponse(r.iter_content(8192), content_type=ctype)
    resp["Content-Security-Policy"] = "sandbox"          # stops uploaded HTML from running
    if not ctype.startswith("image/"):
        resp["Content-Disposition"] = "attachment"       # non-images download, never display
    return resp


@api_view(["GET"])
def gifs(request):
    if not request.user.is_authenticated:
        raise NotAuthenticated()
    key = os.environ.get("GIPHY_API_KEY")
    if not key:
        return Response([])
    q = request.query_params.get("q", "").strip()
    params = {"api_key": key, "limit": 18, "rating": "g"}
    if q:
        params["q"] = q
    endpoint = "search" if q else "trending"
    r = requests.get(f"https://api.giphy.com/v1/gifs/{endpoint}", params=params, timeout=8)
    r.raise_for_status()
    out = []
    for g in r.json().get("data", []):
        imgs = g["images"]
        out.append({
            "id": g["id"],
            "url": imgs["original"]["url"],
            "preview": imgs["fixed_width_small"]["url"],
        })
    return Response(out)