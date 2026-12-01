# Copyright 2026 Twisted Genetics
#
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Key-free ECB equality-structure fingerprint for the mc-101-boot payload.

The MC1X xorpatch carries mc-101-boot encrypted with 3DES in ECB mode
(edco/mc-101-re @69bf1f0 mc-101-boot/xtask/src/main.rs L177: boot_raw padded
to 16 bytes, then `des3.encrypt_ecb(boot_raw)`). ECB maps equal 8-byte
plaintext blocks to equal ciphertext blocks, so the *pattern of repeated
blocks* (which block equals which earlier block) is visible without the key.

A rebuilt plaintext `mc101-boot.bin` can therefore be compared with the
distributed payload WITHOUT any key material:

* different length            -> certainly a different build;
* different equality pattern  -> certainly a different build;
* same length and pattern     -> CONSISTENT, not proven identical: a change
                                 confined to blocks that occur once (e.g. one
                                 instruction) keeps the pattern unchanged.

No Roland data and no key material is used or produced.
"""

from __future__ import annotations

import hashlib
import struct
from dataclasses import dataclass

BLOCK = 8


def pad16(data: bytes) -> bytes:
    """Same padding as xtask L65-67 (append 0x00 until len % 16 == 0)."""
    return data + b"\x00" * ((-len(data)) % 16)


def canonical_labels(data: bytes) -> list[int]:
    """Label each 8-byte block with the index of its first occurrence."""
    if len(data) % BLOCK:
        raise ValueError("length must be a multiple of 8")
    first: dict[bytes, int] = {}
    out = []
    for i in range(0, len(data), BLOCK):
        b = data[i:i + BLOCK]
        out.append(first.setdefault(b, i // BLOCK))
    return out


@dataclass(frozen=True)
class Fingerprint:
    length: int
    blocks: int
    unique_blocks: int
    repeated_groups: int
    structure_sha256: str

    def to_json(self) -> dict:
        return self.__dict__.copy()


def fingerprint(data: bytes) -> Fingerprint:
    labels = canonical_labels(data)
    counts: dict[int, int] = {}
    for lab in labels:
        counts[lab] = counts.get(lab, 0) + 1
    packed = struct.pack(f"<{len(labels)}I", *labels)
    return Fingerprint(
        length=len(data),
        blocks=len(labels),
        unique_blocks=len(counts),
        repeated_groups=sum(1 for c in counts.values() if c > 1),
        structure_sha256=hashlib.sha256(packed).hexdigest(),
    )


def first_structural_difference(a: bytes, b: bytes) -> int | None:
    """Index of the first block whose label differs (None if identical structure)."""
    la, lb = canonical_labels(a), canonical_labels(b)
    for i, (x, y) in enumerate(zip(la, lb)):
        if x != y:
            return i
    if len(la) != len(lb):
        return min(len(la), len(lb))
    return None


def xorpatch_boot_payload(xorpatch: bytes) -> bytes:
    """Encrypted boot payload inside an MC1X v2 file (offset 0xBC, length at 0xB8).

    Only version 2 is accepted: the first upstream release (mc-107 4c607c2)
    used an older layout, and reading it with v2 offsets gives a meaningless
    "payload".
    """
    if len(xorpatch) < 0xBC or xorpatch[:4] != b"MC1X":
        raise ValueError("not an MC1X file")
    (version,) = struct.unpack_from("<H", xorpatch, 4)
    if version != 2:
        raise ValueError(f"MC1X version {version} not supported (need 2)")
    (boot_len,) = struct.unpack_from("<I", xorpatch, 0xB8)
    if 0xBC + boot_len > len(xorpatch):
        raise ValueError("boot_len runs past the end of the file")
    return xorpatch[0xBC:0xBC + boot_len]
