from channels.testing import WebsocketCommunicator
from django.test import SimpleTestCase

from CursedConvo.asgi import application
from .consumers import USERNAME_TAKEN, online_users


class ChatConsumerTests(SimpleTestCase):
    def setUp(self):
        online_users.clear()

    async def join(self, username):
        socket = WebsocketCommunicator(application, f"/ws/chat/{username}/")
        connected, _ = await socket.connect()
        self.assertTrue(connected)
        return socket

    async def test_message_reaches_everyone(self):
        alice, bob = await self.join("alice"), await self.join("bob")
        for socket in (alice, bob):
            self.assertEqual(await socket.receive_json_from(), {"type": "joined"})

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
