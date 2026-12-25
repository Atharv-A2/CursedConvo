from datetime import timedelta

from django.db import models
from django.utils import timezone

from .names import random_room_code, random_room_name


class RoomQuerySet(models.QuerySet):
    def active(self):
        return self.filter(last_activity__gt=timezone.now() - Room.LIFETIME)

    def expired(self):
        return self.filter(last_activity__lte=timezone.now() - Room.LIFETIME)


class Room(models.Model):
    LIFETIME = timedelta(hours=24)  # Counted from the last message

    code = models.CharField(max_length=9, unique=True, default=random_room_code)
    name = models.CharField(max_length=50, default=random_room_name)
    created_at = models.DateTimeField(auto_now_add=True)
    last_activity = models.DateTimeField(default=timezone.now, db_index=True)

    objects = RoomQuerySet.as_manager()

    def __str__(self):
        return f"{self.name} ({self.code})"


class Message(models.Model):
    MAX_LENGTH = 2000  # Also set on the input in chat_room.html

    # Empty only for messages sent before rooms existed, which are never shown
    room = models.ForeignKey(Room, on_delete=models.CASCADE, null=True, related_name="messages")
    sender = models.CharField(max_length=150)
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.sender}: {self.content[:50]}"

    def as_dict(self):
        return {
            "id": self.id,
            "sender": self.sender,
            "message": self.content,
            "timestamp": self.created_at.isoformat(),
        }
