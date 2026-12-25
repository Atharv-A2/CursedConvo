from unittest.mock import patch

from channels.testing import WebsocketCommunicator
from django.test import TestCase, TransactionTestCase
from django.utils import timezone

from CursedConvo.asgi import application
from .consumers import HISTORY_SIZE, ROOM_GONE, USERNAME_TAKEN, ChatConsumer, online_users
from .models import Message, Room


def expire(room):
    Room.objects.filter(pk=room.pk).update(last_activity=timezone.now() - Room.LIFETIME)


# Channels closes database connections between messages, which breaks TestCase
class ChatConsumerTests(TransactionTestCase):
    def setUp(self):
        online_users.clear()
        self.room = Room.objects.create()

    async def join(self, username, query="", room=None):
        code = (room or self.room).code
        socket = WebsocketCommunicator(
            application, f"/ws/chat/{code}/{username}/{query}", [(b"origin", b"http://testserver")]
        )
        connected, _ = await socket.connect()
        self.assertTrue(connected)
        return socket

    async def history(self, query="", room=None):
        socket = await self.join("carol", query, room)
        joined = await socket.receive_json_from()
        await socket.disconnect()
        return joined["messages"]

    async def assert_closed(self, socket, code):
        closed = await socket.receive_output()
        self.assertEqual((closed["type"], closed["code"]), ("websocket.close", code))
        await socket.disconnect()

    async def test_message_reaches_everyone(self):
        alice, bob = await self.join("alice"), await self.join("bob")
        for socket in (alice, bob):
            self.assertEqual(await socket.receive_json_from(), {"type": "joined", "messages": []})

        await alice.send_json_to({"type": "message", "text": "hello"})
        for socket in (alice, bob):
            data = await socket.receive_json_from()
            self.assertEqual((data["sender"], data["message"]), ("alice", "hello"))

        await alice.disconnect()
        await bob.disconnect()
        self.assertEqual(online_users, {})

    async def test_typing_is_shared_but_not_saved(self):
        alice, bob = await self.join("alice"), await self.join("bob")
        await bob.receive_json_from()
        await alice.send_json_to({"type": "typing"})
        self.assertEqual(await bob.receive_json_from(), {"type": "typing", "user": "alice"})
        self.assertEqual(await Message.objects.acount(), 0)
        await alice.disconnect()
        await bob.disconnect()

    async def test_malformed_messages_are_ignored(self):
        alice = await self.join("alice")
        await alice.receive_json_from()
        for text in ("not json", "[]", "5", "{}", '{"type": "message"}', '{"type": "message", "text": 5}'):
            await alice.send_to(text_data=text)
        self.assertTrue(await alice.receive_nothing())
        await alice.disconnect()

    async def test_other_sites_cannot_connect(self):
        socket = WebsocketCommunicator(
            application, f"/ws/chat/{self.room.code}/alice/", [(b"origin", b"https://evil.example")]
        )
        connected, _ = await socket.connect()
        self.assertFalse(connected)

    async def test_rooms_are_separate(self):
        other = await Room.objects.acreate()
        alice, other_alice = await self.join("alice"), await self.join("alice", room=other)
        await alice.receive_json_from()
        await other_alice.receive_json_from()

        await alice.send_json_to({"type": "message", "text": "secret"})
        await alice.receive_json_from()
        self.assertTrue(await other_alice.receive_nothing())
        self.assertEqual(await self.history(room=other), [])
        self.assertEqual(len(await self.history()), 1)

        await alice.disconnect()
        await other_alice.disconnect()

    async def test_duplicate_is_rejected_without_removing_original(self):
        alice = await self.join("alice")
        await self.assert_closed(await self.join("alice"), USERNAME_TAKEN)
        self.assertEqual(online_users, {self.room.code: {"alice"}})
        await alice.disconnect()

    async def test_history_on_join_and_reconnect(self):
        ids = [
            (await Message.objects.acreate(room=self.room, sender="alice", content=str(n))).id
            for n in range(HISTORY_SIZE + 10)
        ]
        self.assertEqual([m["id"] for m in await self.history()], ids[-HISTORY_SIZE:])
        self.assertEqual([m["id"] for m in await self.history(f"?after={ids[2]}")], ids[3:])
        self.assertEqual(await self.history(f"?after={ids[-1]}"), [])
        self.assertEqual(len(await self.history("?after=junk")), HISTORY_SIZE)

    async def test_sent_messages_are_saved_unless_too_long(self):
        alice = await self.join("alice")
        await alice.receive_json_from()
        await alice.send_json_to({"type": "message", "text": "x" * (Message.MAX_LENGTH + 1)})
        await alice.send_json_to({"type": "message", "text": "hello"})
        self.assertEqual((await alice.receive_json_from())["message"], "hello")
        await alice.disconnect()
        self.assertEqual([m["message"] for m in await self.history()], ["hello"])

    async def test_sending_restarts_the_expiry(self):
        before = self.room.last_activity
        alice = await self.join("alice")
        await alice.receive_json_from()
        await alice.send_json_to({"type": "message", "text": "hello"})
        await alice.receive_json_from()
        await self.room.arefresh_from_db()
        self.assertGreater(self.room.last_activity, before)
        await alice.disconnect()

    async def test_expired_room_cannot_be_used(self):
        alice = await self.join("alice")
        await alice.receive_json_from()
        await Room.objects.filter(pk=self.room.pk).aupdate(last_activity=timezone.now() - Room.LIFETIME)

        await alice.send_json_to({"type": "message", "text": "too late"})
        await self.assert_closed(alice, ROOM_GONE)
        await self.assert_closed(await self.join("bob"), ROOM_GONE)
        self.assertEqual(await Message.objects.acount(), 0)

    async def test_username_is_freed_after_an_error(self):
        with patch.object(ChatConsumer, "get_history", side_effect=RuntimeError):
            socket = await self.join("alice")
            with self.assertRaises(RuntimeError):
                await socket.wait()
        self.assertEqual(online_users, {})


class RoomViewTests(TestCase):
    def test_create_opens_a_new_room(self):
        response = self.client.post("/chat/create/", follow=True)
        self.assertContains(response, Room.objects.get().name)
        self.assertEqual(self.client.get("/chat/create/").status_code, 405)

    def test_join_accepts_codes_and_links(self):
        code = Room.objects.create().code
        for text in (code, code.upper(), code.replace("-", ""), f" http://testserver/chat/{code}/ "):
            with self.subTest(text):
                self.assertRedirects(self.client.get("/chat/join/", {"code": text}), f"/chat/{code}/")
        self.assertEqual(self.client.get("/chat/join/", {"code": "nope"}).status_code, 400)

    def test_expired_rooms_are_deleted_with_their_messages(self):
        old, current = Room.objects.create(), Room.objects.create()
        for room in (old, current):
            Message.objects.create(room=room, sender="alice", content="hi")
        expire(old)

        self.assertContains(self.client.get(f"/chat/{old.code}/"), "expired", status_code=404)
        self.assertEqual(list(Room.objects.all()), [current])
        self.assertEqual(Message.objects.get().room, current)
