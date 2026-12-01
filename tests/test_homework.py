import asyncio
import json
import unittest

from websockets.asyncio.client import connect
from websockets.asyncio.server import serve
from websockets.exceptions import ConnectionClosedOK

from protobuf_demo.benchmark import DATA, encode_json, decode_json
from protobuf_demo.chat_pb2 import ChatMessage
from ws_chat.server import ChatServer


class ProtobufTest(unittest.TestCase):
    def test_roundtrip(self):
        message = ChatMessage(**DATA)
        payload = message.SerializeToString()
        self.assertEqual(ChatMessage.FromString(payload), message)
        self.assertEqual(decode_json(encode_json()), DATA)
        self.assertLess(len(payload), len(encode_json()))


class ChatTest(unittest.IsolatedAsyncioTestCase):
    async def test_two_clients_ping_and_close(self):
        chat = ChatServer()
        async with serve(chat.handler, "127.0.0.1", 0, ping_interval=None) as server:
            port = server.sockets[0].getsockname()[1]
            uri = f"ws://127.0.0.1:{port}"
            async with connect(uri, ping_interval=None) as alice, connect(uri, ping_interval=None) as bob:
                self.assertEqual(len(chat.clients), 2)
                for sender, name, text in [(alice, "Alice", "Привет!"), (bob, "Bob", "Привет, Alice!")]:
                    message = {"sender": name, "text": text}
                    await sender.send(json.dumps(message, ensure_ascii=False))
                    for client in (alice, bob):
                        self.assertEqual(json.loads(await asyncio.wait_for(client.recv(), 3)), message)
                # Explicit Ping from each client; server responds with matching Pong.
                for client in (alice, bob):
                    pong = await client.ping(b"client-check")
                    self.assertGreaterEqual(await asyncio.wait_for(pong, 3), 0)
                # Ping from the server; clients respond automatically.
                for connection in tuple(chat.clients):
                    pong = await connection.ping(b"server-check")
                    self.assertGreaterEqual(await asyncio.wait_for(pong, 3), 0)
                await alice.send("not json")
                self.assertIn("error", json.loads(await asyncio.wait_for(alice.recv(), 3)))
                await alice.close(code=1000, reason="User left")
                self.assertEqual(alice.close_code, 1000)
                with self.assertRaises(ConnectionClosedOK):
                    await alice.recv()
                for _ in range(100):
                    if len(chat.clients) == 1:
                        break
                    await asyncio.sleep(0.01)
                self.assertEqual(len(chat.clients), 1)
                message = {"sender": "Bob", "text": "Still connected"}
                await bob.send(json.dumps(message))
                self.assertEqual(json.loads(await asyncio.wait_for(bob.recv(), 3)), message)
                await bob.close(code=1000)
                self.assertEqual(bob.close_code, 1000)
        self.assertEqual(len(chat.clients), 0)
