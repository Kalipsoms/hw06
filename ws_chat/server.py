"""Local WebSocket chat server: broadcast text messages to all clients."""
import argparse
import asyncio
import json
import logging

from websockets.asyncio.server import serve, broadcast
from websockets.exceptions import ConnectionClosed

LOG = logging.getLogger(__name__)


class ChatServer:
    def __init__(self):
        self.clients = set()

    async def handler(self, websocket):
        self.clients.add(websocket)
        LOG.info("Connected: %s (%d clients)", websocket.remote_address, len(self.clients))
        try:
            async for raw in websocket:
                try:
                    data = json.loads(raw)
                    if (not isinstance(raw, str) or not isinstance(data, dict)
                            or not isinstance(data.get("sender"), str)
                            or not isinstance(data.get("text"), str)
                            or not data["sender"].strip() or not data["text"].strip()):
                        raise ValueError("Expected non-empty sender and text")
                except (ValueError, TypeError):
                    await websocket.send(json.dumps({"error": "Expected non-empty sender and text"}))
                    continue
                message = json.dumps({"sender": data["sender"], "text": data["text"]}, ensure_ascii=False)
                broadcast(self.clients, message)
        except ConnectionClosed as exc:
            LOG.info("Connection closed: %s", exc)
        finally:
            self.clients.discard(websocket)
            LOG.info("Disconnected: %s (%d clients)", websocket.remote_address, len(self.clients))


async def run(host, port):
    chat = ChatServer()
    # The library sends periodic Ping frames and handles incoming Ping/Pong.
    async with serve(chat.handler, host, port, ping_interval=10, ping_timeout=10,
                     max_size=65536) as server:
        LOG.info("Listening on ws://%s:%d", host, port)
        await server.serve_forever()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    try:
        asyncio.run(run(args.host, args.port))
    except KeyboardInterrupt:
        print("Server stopped")


if __name__ == "__main__":
    main()
