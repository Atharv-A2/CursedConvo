import json
from collections import defaultdict
from urllib.parse import parse_qs

from channels.generic.websocket import AsyncWebsocketConsumer
from django.utils import timezone

from .models import Message, Room

online_users = defaultdict(set)  # Room code -> usernames

# WebSocket close codes, also used in chat_room.html
USERNAME_TAKEN = 4001
ROOM_GONE = 4004

HISTORY_SIZE = 50  # Messages shown to someone who has just joined
CATCH_UP_LIMIT = 500  # Most messages sent to someone who is reconnecting

class ChatConsumer(AsyncWebsocketConsumer):
    joined = False

    async def __call__(self, scope, receive, send):
        # Runs however the connection ends, even on an error, so that a
        # username is never left stuck as taken
        try:
            await super().__call__(scope, receive, send)
        finally:
            await self.leave()

    async def connect(self):
        self.username = self.scope['url_route']['kwargs']['username']
        self.code = self.scope['url_route']['kwargs']['code']
        self.room_group_name = f"chat_{self.code}"

        self.room = await Room.objects.active().filter(code=self.code).afirst()
        if self.room is None:
            await self.reject(ROOM_GONE)
            return

        #handles the same username error
        if self.username in online_users[self.code]:
            await self.reject(USERNAME_TAKEN)
            return

        #Otherwise it adds the new user to the room's online users
        online_users[self.code].add(self.username)
        self.joined = True

        # Join the group before reading history so no message falls in between.
        # One that arrives both ways is skipped by the page using its id.
        await self.channel_layer.group_add(
            self.room_group_name,
            self.channel_name
        )
        await self.accept()
        await self.send(text_data=json.dumps({
            "type": "joined",
            "messages": await self.get_history(),
        }))
        await self.notify_online_users()

    async def reject(self, close_code):
        # Browsers only see the close code if the connection was accepted first
        await self.accept()
        await self.close(code=close_code)

    async def leave(self):
        # A rejected duplicate must not remove the real user's name
        if self.joined:
            self.joined = False
            online_users[self.code].discard(self.username)
            if not online_users[self.code]:
                del online_users[self.code]
            await self.channel_layer.group_discard(
                self.room_group_name,
                self.channel_name
            )
            await self.notify_online_users()

    async def get_history(self):
        """Recent messages, or the ones missed since ?after=<id> when reconnecting."""
        messages = Message.objects.filter(room=self.room).order_by("-id")
        limit = HISTORY_SIZE

        after = parse_qs(self.scope["query_string"].decode()).get("after", [""])[0]
        if after.isdecimal() and len(after) < 19:  # Longer would overflow the id column
            messages = messages.filter(id__gt=int(after))
            limit = CATCH_UP_LIMIT

        history = [message.as_dict() async for message in messages[:limit]]
        history.reverse()  # Oldest first
        return history

    async def receive(self, text_data=None, bytes_data=None):
        """Expects {"type": "message", "text": "..."} or {"type": "typing"}."""
        try:
            data = json.loads(text_data or "")
        except ValueError:
            return
        if not self.joined or not isinstance(data, dict):
            return

        if data.get("type") == "typing":
            await self.channel_layer.group_send(
                self.room_group_name,
                {"type": "chat_typing", "user": self.username}
            )
        elif data.get("type") == "message":
            await self.save_and_send(data.get("text"))

    async def save_and_send(self, text):
        if not isinstance(text, str) or not text.strip() or len(text) > Message.MAX_LENGTH:
            return

        # Each message restarts the room's 24 hours, unless they have already run out
        if not await Room.objects.active().filter(pk=self.room.pk).aupdate(last_activity=timezone.now()):
            await self.close(code=ROOM_GONE)
            return

        message = await Message.objects.acreate(
            room=self.room, sender=self.username, content=text
        )
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                "type": "chat_message",
                "message": message.as_dict(),
            }
        )

    async def chat_message(self, event):
        await self.send(text_data=json.dumps(event["message"]))

    async def chat_typing(self, event):
        await self.send(text_data=json.dumps({"type": "typing", "user": event["user"]}))

    async def notify_online_users(self):
        await self.channel_layer.group_send(
            f"online_{self.code}",
            {
                "type": "update_online_users",
                "users": sorted(online_users.get(self.code, ()))
            }
        )


class OnlineUsersConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.code = self.scope['url_route']['kwargs']['code']
        await self.channel_layer.group_add(
            f"online_{self.code}",
            self.channel_name
        )
        await self.accept()
        await self.send_online_users()

    async def disconnect(self, close_code):
        await self.channel_layer.group_discard(
            f"online_{self.code}",
            self.channel_name
        )

    async def send_online_users(self):
        await self.send(text_data=json.dumps({
            "users": sorted(online_users.get(self.code, ()))
        }))

    async def update_online_users(self, event):
        await self.send(text_data=json.dumps({
            "users": event["users"]
        }))