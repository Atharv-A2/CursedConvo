import re

from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from .models import Room
from .names import ADJECTIVES, NOUNS


def home(request, error="", status=200):
    return render(request, "chat/home.html", {"error": error}, status=status)


@require_POST
def create_room(request):
    Room.objects.expired().delete()  # Also deletes their messages
    return redirect("chat_room", code=Room.objects.create().code)


def join_room(request):
    """Accepts a room code, with or without the dash, or a whole invite link."""
    text = request.GET.get("code", "").strip().lower()
    match = re.search(r"(?:^|/)([a-z0-9]{4})-?([a-z0-9]{4})/?$", text)
    if not match:
        return home(request, "That doesn't look like a room code or invite link.", 400)
    return redirect("chat_room", code="-".join(match.groups()))


def chat_room(request, code):
    Room.objects.expired().delete()
    room = Room.objects.filter(code=code.lower()).first()
    if room is None:
        return home(request, "That room doesn't exist or has expired.", 404)
    return render(request, "chat/chat_room.html", {
        "room": room,
        "name_words": {"adjectives": ADJECTIVES, "nouns": NOUNS},
    })
