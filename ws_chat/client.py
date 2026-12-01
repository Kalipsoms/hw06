"""Interactive WebSocket client. /ping checks Pong; /quit closes the connection."""
import argparse
import asyncio
import json

from websockets.asyncio.client import connect
from websockets.exceptions import ConnectionClosed


async def receive(websocket):
    async for raw in websocket:
        data = json.loads(raw)
        if "error" in data:
            print(f"\nОшибка: {data['error']}", flush=True)
        else:
            print(f"\n{data['sender']}: {data['text']}", flush=True)


async def send(websocket, name):
    while True:
        try:
            text = (await asyncio.to_thread(input, "> ")).strip()
        except EOFError:
            text = "/quit"
        if text == "/quit":
            await websocket.close(code=1000, reason="User left")
            return
        if text == "/ping":
            pong = await websocket.ping()
            try:
                latency = await asyncio.wait_for(pong, timeout=5)
                print(f"Pong получен: {latency * 1000:.2f} мс")
            except TimeoutError:
                print("Pong не получен за 5 секунд")
                await websocket.close(code=1001, reason="Ping timeout")
                return
        elif text:
            await websocket.send(json.dumps({"sender": name, "text": text}, ensure_ascii=False))


async def run(uri, name):
    async with connect(uri, ping_interval=10, ping_timeout=10) as websocket:
        print(f"Подключено: {name}. /ping — проверка связи, /quit — выход.")
        # Reading the console in a worker thread keeps the receive loop responsive.
        receiver = asyncio.create_task(receive(websocket))
        try:
            await send(websocket, name)
        finally:
            await websocket.close()
            await asyncio.gather(receiver, return_exceptions=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name")
    parser.add_argument("--uri", default="ws://127.0.0.1:8765")
    args = parser.parse_args()
    if not args.name.strip():
        parser.error("name must not be empty")
    try:
        asyncio.run(run(args.uri, args.name))
    except (KeyboardInterrupt, ConnectionClosed, OSError) as exc:
        print(f"Соединение завершено: {exc}")


if __name__ == "__main__":
    main()
