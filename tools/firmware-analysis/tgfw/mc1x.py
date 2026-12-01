# Copyright 2026 Twisted Genetics
#
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""MC1X v2 (mc-101-boot xorpatch) header parser — metadata only.

Layout derived from the consumer in upstream docs/index.html at the pinned
commit (see UPSTREAM.md). There is no published specification. Cross-checked
2026-12-01 against the producer, edco/mc-101-re @ 69bf1f0
mc-101-boot/xtask/src/main.rs L212-244 (not vendored): every offset below
agrees, the u16 at 0x006 is written as 0, hook_offset is written as 0x78, and
boot_enc is the 3DES-ECB encryption of the boot binary zero-padded to 16 bytes
(L65-67, L177).

    0x000  magic            b"MC1X"
    0x004  version          u16 (index.html requires 2)
    0x006  (unused)         u16 (written as 0 by xtask; not read by index.html)
    0x008  sha256_in        32 bytes  expected SHA-256 of stock RPG69_C0A_up.bin
    0x028  sha256_out       32 bytes  expected SHA-256 of patched RPG69_C0A_up.bin
    0x048  stock_payload_len u32      bytes copied verbatim after the 96-byte header
    0x04C  header_xor       96 bytes  XOR delta for the container header
    0x0AC  hook_offset      u32       absolute offset of the 8-byte hook block
    0x0B0  hook_xor         8 bytes   XOR delta for the hook block
    0x0B8  boot_len         u32       length of the appended encrypted bootloader
    0x0BC  boot_enc         boot_len bytes
    ...    footer           64 bytes  replacement container footer

This module deliberately does NOT implement application of the patch: the
project does not redistribute or build modified Roland containers (see
docs/LICENSING_REVIEW.md, section 5).
"""

from __future__ import annotations

import hashlib
import struct
from dataclasses import dataclass

MAGIC = b"MC1X"
FIXED_HEADER = 0xBC
FOOTER_LEN = 64
CONTAINER_HEADER_LEN = 96


class Mc1xFormatError(ValueError):
    pass


@dataclass(frozen=True)
class Mc1xInfo:
    version: int
    reserved: int
    sha256_in: str
    sha256_out: str
    stock_payload_len: int
    hook_offset: int
    boot_len: int
    file_len: int
    file_sha256: str

    @property
    def expected_stock_container_len(self) -> int:
        """Stock container = 96-byte header + payload + 64-byte footer (as assumed by index.html)."""
        return CONTAINER_HEADER_LEN + self.stock_payload_len + FOOTER_LEN

    @property
    def expected_output_len(self) -> int:
        return CONTAINER_HEADER_LEN + self.stock_payload_len + self.boot_len + FOOTER_LEN

    def to_json(self) -> dict:
        return {
            "version": self.version,
            "reserved_u16": self.reserved,
            "sha256_stock_input": self.sha256_in,
            "sha256_patched_output": self.sha256_out,
            "stock_payload_len": self.stock_payload_len,
            "expected_stock_container_len": self.expected_stock_container_len,
            "hook_offset": f"0x{self.hook_offset:X}",
            "boot_len": self.boot_len,
            "expected_output_len": self.expected_output_len,
            "file_len": self.file_len,
            "file_sha256": self.file_sha256,
        }


def parse(data: bytes) -> Mc1xInfo:
    if len(data) < FIXED_HEADER:
        raise Mc1xFormatError("file shorter than MC1X fixed header")
    if data[:4] != MAGIC:
        raise Mc1xFormatError(f"bad magic {data[:4]!r}")
    version, reserved = struct.unpack_from("<HH", data, 4)
    stock_len = struct.unpack_from("<I", data, 0x48)[0]
    hook_off = struct.unpack_from("<I", data, 0xAC)[0]
    boot_len = struct.unpack_from("<I", data, 0xB8)[0]
    if FIXED_HEADER + boot_len + FOOTER_LEN != len(data):
        raise Mc1xFormatError(
            f"length mismatch: header says boot_len={boot_len}, file is {len(data)} bytes "
            f"(expected {FIXED_HEADER + boot_len + FOOTER_LEN})")
    return Mc1xInfo(
        version=version,
        reserved=reserved,
        sha256_in=data[0x08:0x28].hex(),
        sha256_out=data[0x28:0x48].hex(),
        stock_payload_len=stock_len,
        hook_offset=hook_off,
        boot_len=boot_len,
        file_len=len(data),
        file_sha256=hashlib.sha256(data).hexdigest(),
    )
