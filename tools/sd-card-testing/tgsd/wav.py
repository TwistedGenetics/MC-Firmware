# Copyright 2026 Twisted Genetics
#
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Deterministic test-tone WAV files for on-device import/read tests.

Each file i is a 16-bit PCM mono 44.1 kHz sine at 220 Hz * 2^(i/12) (one
semitone per index), so files are distinguishable by ear on the MC-101 and
by frequency analysis on a computer. An optional LIST/INFO chunk carrying
"TGSD run=<id> index=<i>" is placed AFTER the data chunk so that simple WAV
parsers that expect "fmt " then "data" are unaffected.

The manifest records SHA-256 for every file so the computer can confirm the
bytes the device read were the bytes that were written.
"""

from __future__ import annotations

import hashlib
import json
import math
import struct
from pathlib import Path

RATE = 44100


def tone_frequency(index: int) -> float:
    return 220.0 * (2.0 ** (index / 12.0))


def make_wav(index: int, seconds: float = 2.0, run_id: str = "", info_chunk: bool = True) -> bytes:
    n = int(RATE * seconds)
    f = tone_frequency(index)
    amp = 0.5 * 32767
    fade = int(RATE * 0.01)
    samples = bytearray(2 * n)
    for i in range(n):
        g = min(1.0, i / fade, (n - 1 - i) / fade) if fade else 1.0
        struct.pack_into("<h", samples, 2 * i, int(round(amp * g * math.sin(2 * math.pi * f * i / RATE))))
    fmt = struct.pack("<4sIHHIIHH", b"fmt ", 16, 1, 1, RATE, RATE * 2, 2, 16)
    data = struct.pack("<4sI", b"data", len(samples)) + bytes(samples)
    extra = b""
    if info_chunk:
        txt = f"TGSD run={run_id} index={index} freq={f:.3f}Hz".encode("ascii") + b"\x00"
        if len(txt) % 2:
            txt += b"\x00"
        icmt = struct.pack("<4sI", b"ICMT", len(txt)) + txt
        extra = struct.pack("<4sI4s", b"LIST", 4 + len(icmt), b"INFO") + icmt
    body = b"WAVE" + fmt + data + extra
    return struct.pack("<4sI", b"RIFF", len(body)) + body


def write_set(outdir: Path, count: int, seconds: float = 2.0, run_id: str = "", info_chunk: bool = True) -> dict:
    outdir.mkdir(parents=True, exist_ok=True)
    manifest = {"format": "tgsd-wav/1", "run_id": run_id, "files": []}
    for i in range(count):
        name = f"TGT{i:05d}.WAV"
        data = make_wav(i, seconds, run_id, info_chunk)
        (outdir / name).write_bytes(data)
        manifest["files"].append({"name": name, "index": i, "frequency_hz": round(tone_frequency(i), 3),
                                  "size": len(data), "sha256": hashlib.sha256(data).hexdigest()})
    (outdir / "TGTWAV.JSN").write_text(json.dumps(manifest, indent=1), encoding="utf-8")
    return manifest
