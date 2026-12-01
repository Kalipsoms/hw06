"""Generate a Python protobuf module from a protoc-compiled descriptor."""
import argparse
import importlib.util
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from google.protobuf import descriptor_pb2


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--protoc", help="Path to a protoc executable")
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    executable = args.protoc or shutil.which("protoc")
    if executable:
        command = [executable]
    elif importlib.util.find_spec("grpc_tools") is not None:
        command = [sys.executable, "-m", "grpc_tools.protoc"]
    else:
        parser.error("Install protoc or grpcio-tools, or specify --protoc")
    with tempfile.TemporaryDirectory() as temp:
        descriptor_path = Path(temp) / "chat.desc"
        subprocess.run(command + [f"-I{root}",
                                  f"--descriptor_set_out={descriptor_path}",
                                  "chat.proto"], cwd=root, check=True)
        descriptors = descriptor_pb2.FileDescriptorSet.FromString(descriptor_path.read_bytes())
    descriptor = next(item for item in descriptors.file if item.name == "chat.proto")
    # Use the descriptor-pool/builder format supported by modern protobuf runtimes,
    # including when the available protoc executable is an older version.
    source = (
        "# Generated from chat.proto by generate.py. DO NOT EDIT.\n"
        "from google.protobuf import descriptor_pool as _descriptor_pool\n"
        "from google.protobuf.internal import builder as _builder\n\n"
        f"DESCRIPTOR = _descriptor_pool.Default().AddSerializedFile({descriptor.SerializeToString()!r})\n"
        "_builder.BuildMessageAndEnumDescriptors(DESCRIPTOR, globals())\n"
        "_builder.BuildTopDescriptorsAndMessages(DESCRIPTOR, __name__, globals())\n"
    )
    (root / "chat_pb2.py").write_text(source, encoding="utf-8")
    print("Generated protobuf_demo/chat_pb2.py")


if __name__ == "__main__":
    main()
