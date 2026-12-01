# Copyright 2026 Twisted Genetics
#
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Stamped, seeded test data for full-capacity read/write verification.

Every 4096-byte block written by this module starts with a 32-byte stamp:

    0   8  magic      b"TGSDBLK1"
    8   8  run_id     random per fill run (also stored in the manifest)
    16  4  file_index u32
    20  8  block_index u64 (within the file)
    28  4  reserved   zero

followed by 4064 bytes of pseudo-random payload derived deterministically
from (run_id, file_index, chunk_index). Because every block names itself, a
verification failure can be classified instead of just counted:

    payload_corrupt  stamp is correct, payload bytes differ   -> bit errors
    aliased          stamp names a DIFFERENT block of this run -> address
                     wraparound / misdirected write (the signature of a
                     capacity or address-width bug, or a fake card)
    stale            stamp from a different run                -> lost write
    erased           block is all 0x00 or all 0xFF             -> never written / trimmed
    garbage          anything else

Files use 8.3 names (TG000001.BIN) inside TGSDTEST/ so no long-filename
support is needed on any device that later reads them.
"""

from __future__ import annotations

import errno
import hashlib
import json
import os
import random
import struct
import time
from dataclasses import dataclass, field
from pathlib import Path

MAGIC = b"TGSDBLK1"
BLOCK = 4096
STAMP = struct.Struct("<8s8sIQI")  # 32 bytes
CHUNK_BLOCKS = 256  # 1 MiB generation unit
CHUNK = BLOCK * CHUNK_BLOCKS
DIRNAME = "TGSDTEST"
MANIFEST = "MANIFEST.JSN"
DEFAULT_FILE_SIZE = 1 << 30  # 1 GiB; FAT32 files must stay below 4 GiB


def _chunk_seed(run_id: bytes, file_index: int, chunk_index: int) -> int:
    h = hashlib.blake2b(run_id + struct.pack("<IQ", file_index, chunk_index), digest_size=16).digest()
    return int.from_bytes(h, "little")


def make_chunk(run_id: bytes, file_index: int, chunk_index: int) -> bytes:
    """Return the full 1 MiB chunk `chunk_index` of file `file_index`."""
    buf = bytearray(random.Random(_chunk_seed(run_id, file_index, chunk_index)).randbytes(CHUNK))
    first_block = chunk_index * CHUNK_BLOCKS
    for i in range(CHUNK_BLOCKS):
        STAMP.pack_into(buf, i * BLOCK, MAGIC, run_id, file_index, first_block + i, 0)
    return bytes(buf)


def expected_bytes(run_id: bytes, file_index: int, offset: int, length: int) -> bytes:
    out = bytearray()
    pos = offset
    end = offset + length
    while pos < end:
        ci, co = divmod(pos, CHUNK)
        chunk = make_chunk(run_id, file_index, ci)
        take = min(CHUNK - co, end - pos)
        out += chunk[co:co + take]
        pos += take
    return bytes(out)


@dataclass
class Diagnosis:
    blocks_checked: int = 0
    ok: int = 0
    payload_corrupt: int = 0
    aliased: int = 0
    stale: int = 0
    erased: int = 0
    garbage: int = 0
    short: int = 0
    examples: list[dict] = field(default_factory=list)

    @property
    def bad(self) -> int:
        return self.payload_corrupt + self.aliased + self.stale + self.erased + self.garbage + self.short

    def merge(self, o: "Diagnosis", max_examples: int = 20) -> None:
        for k in ("blocks_checked", "ok", "payload_corrupt", "aliased", "stale", "erased", "garbage", "short"):
            setattr(self, k, getattr(self, k) + getattr(o, k))
        self.examples.extend(o.examples[: max(0, max_examples - len(self.examples))])

    def to_json(self) -> dict:
        return {k: getattr(self, k) for k in ("blocks_checked", "ok", "payload_corrupt", "aliased", "stale",
                                                 "erased", "garbage", "short")} | {"examples": self.examples}


def classify_block(actual: bytes, expected: bytes, run_id: bytes, file_index: int, block_index: int) -> tuple[str, dict]:
    if actual == expected:
        return "ok", {}
    info = {"file_index": file_index, "block_index": block_index}
    if len(actual) < len(expected):
        return "short", info | {"got": len(actual), "want": len(expected)}
    if actual == b"\x00" * len(actual) or actual == b"\xff" * len(actual):
        return "erased", info | {"fill": f"0x{actual[0]:02X}"}
    if len(actual) >= STAMP.size:
        magic, rid, fidx, bidx, _ = STAMP.unpack_from(actual, 0)
        if magic == MAGIC:
            if rid != run_id:
                return "stale", info | {"found_run": rid.hex()}
            if (fidx, bidx) != (file_index, block_index):
                return "aliased", info | {"found_file_index": fidx, "found_block_index": bidx}
            diff = sum(1 for a, b in zip(actual, expected) if a != b)
            return "payload_corrupt", info | {"differing_bytes": diff}
    return "garbage", info


def verify_file(path: Path, run_id: bytes, file_index: int, size: int, max_examples: int = 20) -> Diagnosis:
    d = Diagnosis()
    with open(path, "rb") as f:
        ci = 0
        pos = 0
        while pos < size:
            want_len = min(CHUNK, size - pos)
            actual = f.read(want_len)
            expected = make_chunk(run_id, file_index, ci)[:want_len]
            if actual == expected:
                n = (want_len + BLOCK - 1) // BLOCK
                d.blocks_checked += n
                d.ok += n
            else:
                for b in range(0, want_len, BLOCK):
                    kind, info = classify_block(actual[b:b + BLOCK], expected[b:b + BLOCK], run_id, file_index,
                                                ci * CHUNK_BLOCKS + b // BLOCK)
                    d.blocks_checked += 1
                    setattr(d, kind, getattr(d, kind) + 1)
                    if kind != "ok" and len(d.examples) < max_examples:
                        d.examples.append({"kind": kind, "file": path.name, "offset": pos + b} | info)
                if len(actual) < want_len:
                    break
            pos += want_len
            ci += 1
    return d


# ---------------------------------------------------------------------------
# Fill / verify a mounted volume
# ---------------------------------------------------------------------------

def _load_manifest(root: Path) -> dict:
    return json.loads((root / DIRNAME / MANIFEST).read_text(encoding="utf-8"))


def _save_manifest(root: Path, m: dict) -> None:
    p = root / DIRNAME / MANIFEST
    tmp = p.with_suffix(".TMP")
    tmp.write_text(json.dumps(m, indent=1), encoding="utf-8")
    with open(tmp, "rb+") as f:
        os.fsync(f.fileno())
    os.replace(tmp, p)


def fill(root: Path, file_size: int = DEFAULT_FILE_SIZE, max_bytes: int | None = None,
         stop_at_used: int | None = None, run_id: bytes | None = None, progress=None) -> dict:
    """Write stamped files until the volume is full or a limit is reached.

    Existing TGSDTEST runs are extended (same run_id) rather than replaced.
    """
    if file_size % BLOCK:
        raise ValueError("file_size must be a multiple of 4096")
    d = root / DIRNAME
    d.mkdir(exist_ok=True)
    if (d / MANIFEST).exists():
        m = _load_manifest(root)
        rid = bytes.fromhex(m["run_id"])
        if run_id is not None and run_id != rid:
            raise ValueError("TGSDTEST already holds a different run; remove it first")
    else:
        rid = run_id or os.urandom(8)
        m = {"format": "tgsd-pattern/1", "run_id": rid.hex(), "block": BLOCK, "created": time.time(),
             "files": []}
        _save_manifest(root, m)
    written_total = 0
    stop_reason = "limit"
    index = max((f["index"] for f in m["files"]), default=0) + 1
    while True:
        if max_bytes is not None and written_total >= max_bytes:
            break
        if stop_at_used is not None:
            import shutil
            if shutil.disk_usage(root).used >= stop_at_used:
                stop_reason = "used-threshold"
                break
        name = f"TG{index:06d}.BIN"
        target = file_size if max_bytes is None else min(file_size, max_bytes - written_total)
        written = 0
        full = False
        with open(d / name, "wb") as f:
            ci = 0
            while written < target:
                chunk = make_chunk(rid, index, ci)[: target - written]
                try:
                    f.write(chunk)
                    f.flush()
                except OSError as exc:
                    if exc.errno in (errno.ENOSPC, errno.EFBIG):
                        full = True
                        break
                    raise
                written += len(chunk)
                ci += 1
                if progress:
                    progress(written_total + written)
            try:
                os.fsync(f.fileno())
            except OSError:
                full = True
        actual = (d / name).stat().st_size
        m["files"].append({"index": index, "name": name, "size": actual, "complete": actual == target})
        _save_manifest(root, m)
        written_total += actual
        index += 1
        if full:
            stop_reason = "volume-full"
            break
    return {"run_id": rid.hex(), "bytes_written": written_total, "files": len(m["files"]), "stop": stop_reason}


def verify(root: Path, progress=None, max_examples: int = 20) -> dict:
    m = _load_manifest(root)
    rid = bytes.fromhex(m["run_id"])
    total = Diagnosis()
    per_file = []
    for i, f in enumerate(m["files"]):
        p = root / DIRNAME / f["name"]
        if not p.exists():
            per_file.append({"name": f["name"], "missing": True})
            total.short += 1
            continue
        actual_size = p.stat().st_size
        dg = verify_file(p, rid, f["index"], f["size"], max_examples)
        if actual_size != f["size"]:
            dg.short += 1
            dg.examples.append({"kind": "size_mismatch", "file": f["name"], "manifest": f["size"], "actual": actual_size})
        total.merge(dg, max_examples)
        per_file.append({"name": f["name"], "bad_blocks": dg.bad})
        if progress:
            progress(i + 1, len(m["files"]))
    return {"run_id": m["run_id"], "files": len(m["files"]), "result": "PASS" if total.bad == 0 else "FAIL",
            "diagnosis": total.to_json(), "per_file": per_file}
