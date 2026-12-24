import json
from urllib.parse import parse_qs

from channels.generic.websocket import AsyncWebsocketConsumer

from .models import Message

online_users = set()

USERNAME_TAKEN = 4001  # WebSocket close code, also used in chat_room.html
HISTORY_SIZE = 50  # Messages shown to someone who has just joined
CATCH_UP_LIMIT = 500  # Most messages sent to someone who is reconnecting

class ChatConsumer(AsyncWebsocketConsumer):
    room_group_name = "chat_global_chat"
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

        #handles the same username error
        if self.username in online_users:
            # Browsers only see the close code if the connection was accepted first
            await self.accept()
            await self.close(code=USERNAME_TAKEN)
            return

        #Otherwise it adds the new user to the online_users set
        online_users.add(self.username)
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

    async def leave(self):
        # A rejected duplicate must not remove the real user's name
        if self.joined:
            self.joined = False
            online_users.discard(self.username)
            await self.channel_layer.group_discard(
                self.room_group_name,
                self.channel_name
            )
            await self.notify_online_users()

    async def get_history(self):
        """Recent messages, or the ones missed since ?after=<id> when reconnecting."""
        messages = Message.objects.order_by("-id")
        limit = HISTORY_SIZE

        after = parse_qs(self.scope["query_string"].decode()).get("after", [""])[0]
        if after.isdecimal() and len(after) < 19:  # Longer would overflow the id column
            messages = messages.filter(id__gt=int(after))
            limit = CATCH_UP_LIMIT

        history = [message.as_dict() async for message in messages[:limit]]
        history.reverse()  # Oldest first
        return history

    async def receive(self, text_data=None, bytes_data=None):
        if not self.joined or not text_data or len(text_data) > Message.MAX_LENGTH:
            return

        message = await Message.objects.acreate(sender=self.username, content=text_data)
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                "type": "chat_message",
                "message": message.as_dict(),
            }
        )

    async def chat_message(self, event):
        await self.send(text_data=json.dumps(event["message"]))

    async def notify_online_users(self):
        await self.channel_layer.group_send(
            "online_users_group",
            {
                "type": "update_online_users",
                "users": list(online_users)
            }
        )


class OnlineUsersConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        await self.channel_layer.group_add(
            "online_users_group",
            self.channel_name
        )
        await self.accept()
        await self.send_online_users()

    async def disconnect(self, close_code):
        await self.channel_layer.group_discard(
            "online_users_group",
            self.channel_name
        )

    async def send_online_users(self):
        await self.send(text_data=json.dumps({
            "users": list(online_users)
        }))

    async def update_online_users(self, event):
        await self.send(text_data=json.dumps({
            "users": event["users"]
        }))