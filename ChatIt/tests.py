from unittest.mock import patch

from channels.testing import WebsocketCommunicator
from django.test import TestCase

from CursedConvo.asgi import application
from .consumers import HISTORY_SIZE, ChatConsumer, USERNAME_TAKEN, online_users
from .models import Message


class ChatConsumerTests(TestCase):
    def setUp(self):
        online_users.clear()

    async def join(self, username, query=""):
        socket = WebsocketCommunicator(application, f"/ws/chat/{username}/{query}")
        connected, _ = await socket.connect()
        self.assertTrue(connected)
        return socket

    async def test_message_reaches_everyone(self):
        alice, bob = await self.join("alice"), await self.join("bob")
        for socket in (alice, bob):
            self.assertEqual(await socket.receive_json_from(), {"type": "joined", "messages": []})

        await alice.send_to(text_data="hello")
        for socket in (alice, bob):
            data = await socket.receive_json_from()
            self.assertEqual((data["sender"], data["message"]), ("alice", "hello"))

        await alice.disconnect()
        await bob.disconnect()
        self.assertEqual(online_users, set())

    async def test_duplicate_is_rejected_without_removing_original(self):
        alice = await self.join("alice")
        duplicate = await self.join("alice")
        closed = await duplicate.receive_output()
        self.assertEqual((closed["type"], closed["code"]), ("websocket.close", USERNAME_TAKEN))

        await duplicate.disconnect()
        self.assertEqual(online_users, {"alice"})
        await alice.disconnect()

    async def history(self, query=""):
        socket = await self.join("carol", query)
        joined = await socket.receive_json_from()
        await socket.disconnect()
        return joined["messages"]

    async def test_history_on_join_and_reconnect(self):
        ids = [
            (await Message.objects.acreate(sender="alice", content=str(n))).id
            for n in range(HISTORY_SIZE + 10)
        ]
        self.assertEqual([m["id"] for m in await self.history()], ids[-HISTORY_SIZE:])
        self.assertEqual([m["id"] for m in await self.history(f"?after={ids[2]}")], ids[3:])
        self.assertEqual(await self.history(f"?after={ids[-1]}"), [])
        self.assertEqual(len(await self.history("?after=junk")), HISTORY_SIZE)

    async def test_sent_messages_are_saved_unless_too_long(self):
        alice = await self.join("alice")
        await alice.receive_json_from()
        await alice.send_to(text_data="x" * (Message.MAX_LENGTH + 1))
        await alice.send_to(text_data="hello")
        self.assertEqual((await alice.receive_json_from())["message"], "hello")
        await alice.disconnect()
        self.assertEqual([m["message"] for m in await self.history()], ["hello"])

    async def test_username_is_freed_after_an_error(self):
        with patch.object(ChatConsumer, "get_history", side_effect=RuntimeError):
            socket = WebsocketCommunicator(application, "/ws/chat/alice/")
            await socket.connect()
            with self.assertRaises(RuntimeError):
                await socket.wait()
        self.assertEqual(online_users, set())
