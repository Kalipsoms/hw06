"""Compare binary Protocol Buffers and compact UTF-8 JSON."""
import argparse
import json
import platform
import statistics
import timeit

import google.protobuf

from .chat_pb2 import ChatMessage

DATA = {
    "id": 42,
    "sender": "Alice",
    "text": "Привет! Проверяем форматы данных.",
    "timestamp_ms": 1760000000123,
    "tags": ["chat", "study"],
    "delivered": True,
}


def encode_json():
    return json.dumps(DATA, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def decode_json(payload):
    return json.loads(payload.decode("utf-8"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--iterations", type=int, default=20000)
    parser.add_argument("--repeats", type=int, default=5)
    args = parser.parse_args()
    if args.iterations < 1 or args.repeats < 1:
        parser.error("iterations and repeats must be positive")
    message = ChatMessage(**DATA)
    pb = message.SerializeToString()
    js = encode_json()
    assert ChatMessage.FromString(pb) == message
    assert decode_json(js) == DATA
    cases = [
        ("Protobuf encode", message.SerializeToString),
        ("JSON encode", encode_json),
        ("Protobuf decode", lambda: ChatMessage.FromString(pb)),
        ("JSON decode", lambda: decode_json(js)),
    ]
    print(f"Python {platform.python_version()}, protobuf {google.protobuf.__version__}, {platform.system()} {platform.machine()}")
    print(f"Iterations: {args.iterations}, repeats: {args.repeats}; median, microseconds per operation")
    print(f"Protobuf: {len(pb)} bytes; JSON: {len(js)} bytes")
    print(f"Size reduction: {(1 - len(pb) / len(js)) * 100:.2f}%")
    results = {}
    for name, operation in cases:
        operation()  # warm-up
        samples = timeit.repeat(operation, number=args.iterations, repeat=args.repeats)
        results[name] = statistics.median(samples) / args.iterations * 1e6
        print(f"{name:16s} {results[name]:.3f} us/op")
    for action in ("encode", "decode"):
        print(f"JSON / Protobuf {action} time: {results['JSON ' + action] / results['Protobuf ' + action]:.2f}x")


if __name__ == "__main__":
    main()
