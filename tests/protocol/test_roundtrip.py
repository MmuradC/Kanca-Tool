#!/usr/bin/env python3
"""Python codec conformance tests.

Run from the repository root::

    python3 tests/protocol/test_roundtrip.py

The test is dependency-free (no pytest) so it also runs inside Blender's Python.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "blender_addon" / "kanca"))

import protocol as p  # noqa: E402

FAILURES: list[str] = []


def check(name: str, fn) -> None:
    try:
        fn()
    except Exception as exc:  # noqa: BLE001 - report every failure
        FAILURES.append(f"{name}: {exc}")
        print(f"FAIL {name}: {exc}")
    else:
        print(f"ok   {name}")


def load_vectors() -> list[dict]:
    path = ROOT / "protocol" / "golden" / "vectors.json"
    if not path.exists():
        raise SystemExit(f"missing {path}; run tests/protocol/gen_golden.py first")
    return json.loads(path.read_text(encoding="utf-8"))["vectors"]


def test_frame_roundtrip(vector: dict) -> None:
    payload = bytes.fromhex(vector["payload_hex"])
    frame = p.encode_frame(vector["opcode"], vector["seq"], payload)
    assert frame.hex() == vector["frame_hex"], "frame bytes differ from golden"

    for chunk_size in (1, 2, 3, 5, 7, 11, 64, 4096):
        decoder = p.FrameDecoder()
        frames = []
        for i in range(0, len(frame), chunk_size):
            frames.extend(decoder.feed(frame[i : i + chunk_size]))
        assert len(frames) == 1, f"chunk {chunk_size}: got {len(frames)} frames"
        got = frames[0]
        assert got.opcode == vector["opcode"]
        assert got.seq == vector["seq"]
        assert got.payload == payload


def test_payload_roundtrip(vector: dict) -> None:
    payload = bytes.fromhex(vector["payload_hex"])
    decoded = p.decode_message(vector["opcode"], payload)
    reencoded = p.encode_message(vector["opcode"], decoded)
    assert reencoded.hex() == vector["payload_hex"], (
        f"re-encode differs for {vector['name']}: "
        f"{reencoded.hex()} != {vector['payload_hex']}"
    )


def test_unknown_opcode() -> None:
    try:
        p.decode_message(9999, b"")
    except p.ProtocolError:
        return
    raise AssertionError("unknown opcode did not raise")


def test_truncated_payload() -> None:
    try:
        p.decode_transform(b"\x01")
    except p.ProtocolError:
        return
    raise AssertionError("truncated payload did not raise")


def test_trailing_bytes() -> None:
    payload = p.encode_node_remove(1)
    try:
        p.decode_node_remove(payload + b"\x00")
    except p.ProtocolError:
        return
    raise AssertionError("trailing bytes did not raise")


def test_bad_frame_length() -> None:
    # Full 10-byte header, but length=1 is smaller than opcode+seq.
    try:
        p.FrameDecoder().feed(b"\x01\x00\x00\x00" + b"\x00" * 6)
    except p.ProtocolError:
        return
    raise AssertionError("bad frame length did not raise")


def test_seq_wrap() -> None:
    frame = p.encode_frame(p.Op.PING, 0x1_0000_0001, b"")
    decoded = p.FrameDecoder().feed(frame)[0]
    assert decoded.seq == 1


def test_message_encoders_match_signatures() -> None:
    # Every opcode must have both an encoder and a decoder. BYE has a codec
    # too: its payload is empty, but it still round-trips through the registry.
    assert set(p.ENCODERS) == set(p.DECODERS) == set(p.Op)
    assert len(p.ENCODERS) == len(p.Op)


def main() -> int:
    vectors = load_vectors()
    print(f"loaded {len(vectors)} golden vectors")

    for vector in vectors:
        check(f"frame/{vector['name']}", lambda v=vector: test_frame_roundtrip(v))
        check(f"payload/{vector['name']}", lambda v=vector: test_payload_roundtrip(v))

    check("negative/unknown_opcode", test_unknown_opcode)
    check("negative/truncated_payload", test_truncated_payload)
    check("negative/trailing_bytes", test_trailing_bytes)
    check("negative/bad_frame_length", test_bad_frame_length)
    check("edge/seq_wrap", test_seq_wrap)
    check("registry/encoders", test_message_encoders_match_signatures)

    if FAILURES:
        print(f"\n{len(FAILURES)} failure(s)")
        return 1
    print("\nall Python codec tests passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
