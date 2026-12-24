from django.db import models


class Message(models.Model):
    MAX_LENGTH = 2000  # Also set on the input in chat_room.html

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
