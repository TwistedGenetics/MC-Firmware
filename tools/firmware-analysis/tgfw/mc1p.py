# Copyright 2026 Twisted Genetics
#
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""MC1P v2 patch container parser and structural validator.

Format reference: third_party/edco-mc-107/ROADMAP.md ("MC1P v2 Binary Patch
Format") and third_party/edco-mc-107/sdk/mkpatch.py (reference builder and
reference verifier). This module is an independent re-implementation written
for auditing; it never applies patches to anything.

Header (16 bytes, little-endian):
    magic        [u8; 4] = b"MC1P"
    version      u16     = 2
    record_count u16
    flags        u32     = 0
    crc32        u32     = IEEE CRC-32 of data[16:]

Record prefix (8 bytes): addr u32, len u16, kind u16
    kind 0 WRITE     : expected_crc32 u32 + patch[len]
    kind 1 COPY      : src_addr u32            (memmove len bytes src -> addr)
    kind 2 FILL      : fill_byte u8 + 3 pad    (fill len bytes at addr)
    kind 3 WRITE_RAW : data[len]               (no pre-check)

Differences from the upstream reference verifier (deliberate, see
docs/audits/MC107_UPSTREAM_ENGINEERING_AUDIT.md finding A-07):
  * every record is bounds-checked against the container length;
  * every destination/source range is classified against a target memory map;
  * zero-length records, non-zero padding and non-zero flags are reported;
  * overlapping destination ranges are reported.
"""

from __future__ import annotations

import struct
import zlib
from dataclasses import dataclass, field
from typing import Iterable

MAGIC = b"MC1P"
VERSION = 2
HEADER_SIZE = 16
PREFIX_SIZE = 8

KIND_WRITE = 0
KIND_COPY = 1
KIND_FILL = 2
KIND_WRITE_RAW = 3

KIND_NAMES = {
    KIND_WRITE: "write",
    KIND_COPY: "copy",
    KIND_FILL: "fill",
    KIND_WRITE_RAW: "write_raw",
}

ADDR_MAX = 0x1_0000_0000  # 32-bit physical address space (exclusive)


class Mc1pFormatError(ValueError):
    """Raised when a container cannot be parsed at all."""


def crc32_ieee(data: bytes) -> int:
    """IEEE 802.3 CRC-32 (zlib polynomial), as used by MC1P."""
    return zlib.crc32(data) & 0xFFFF_FFFF


@dataclass(frozen=True)
class Record:
    index: int
    offset: int  # byte offset of the record prefix inside the container
    addr: int
    length: int
    kind: int
    expected_crc32: int | None = None  # WRITE only
    src_addr: int | None = None  # COPY only
    fill_byte: int | None = None  # FILL only
    fill_pad: bytes | None = None  # FILL only (should be 3 x 0x00)
    payload: bytes | None = None  # WRITE / WRITE_RAW

    @property
    def kind_name(self) -> str:
        return KIND_NAMES.get(self.kind, f"unknown({self.kind})")

    @property
    def end(self) -> int:
        return self.addr + self.length

    def to_json(self) -> dict:
        d = {
            "index": self.index,
            "offset": self.offset,
            "addr": f"0x{self.addr:08X}",
            "length": self.length,
            "kind": self.kind_name,
        }
        if self.expected_crc32 is not None:
            d["expected_crc32"] = f"0x{self.expected_crc32:08X}"
        if self.src_addr is not None:
            d["src_addr"] = f"0x{self.src_addr:08X}"
        if self.fill_byte is not None:
            d["fill_byte"] = f"0x{self.fill_byte:02X}"
        return d


@dataclass(frozen=True)
class Header:
    magic: bytes
    version: int
    record_count: int
    flags: int
    crc32: int


@dataclass
class Container:
    header: Header
    records: list[Record]
    size: int
    computed_crc32: int
    trailing_bytes: int

    @property
    def crc_ok(self) -> bool:
        return self.computed_crc32 == self.header.crc32


def parse(data: bytes) -> Container:
    """Parse an MC1P v2 container.

    Raises Mc1pFormatError only when the structure cannot be walked at all
    (short header, truncated record). Semantic problems (bad CRC, wrong
    version, unknown kind) are left for validate() so that a report can still
    be produced.
    """
    if len(data) < HEADER_SIZE:
        raise Mc1pFormatError(f"container is {len(data)} bytes; header needs {HEADER_SIZE}")
    magic, version, count, flags, crc = struct.unpack_from("<4sHHII", data, 0)
    header = Header(magic, version, count, flags, crc)
    records: list[Record] = []
    off = HEADER_SIZE
    for idx in range(count):
        if off + PREFIX_SIZE > len(data):
            raise Mc1pFormatError(f"record {idx}: truncated prefix at offset {off}")
        addr, length, kind = struct.unpack_from("<IHH", data, off)
        body = off + PREFIX_SIZE
        if kind == KIND_WRITE:
            need = 4 + length
            if body + need > len(data):
                raise Mc1pFormatError(f"record {idx}: WRITE body truncated at offset {body}")
            (exp,) = struct.unpack_from("<I", data, body)
            rec = Record(idx, off, addr, length, kind, expected_crc32=exp,
                         payload=bytes(data[body + 4: body + 4 + length]))
        elif kind == KIND_COPY:
            need = 4
            if body + need > len(data):
                raise Mc1pFormatError(f"record {idx}: COPY body truncated at offset {body}")
            (src,) = struct.unpack_from("<I", data, body)
            rec = Record(idx, off, addr, length, kind, src_addr=src)
        elif kind == KIND_FILL:
            need = 4
            if body + need > len(data):
                raise Mc1pFormatError(f"record {idx}: FILL body truncated at offset {body}")
            rec = Record(idx, off, addr, length, kind, fill_byte=data[body],
                         fill_pad=bytes(data[body + 1: body + 4]))
        elif kind == KIND_WRITE_RAW:
            need = length
            if body + need > len(data):
                raise Mc1pFormatError(f"record {idx}: WRITE_RAW body truncated at offset {body}")
            rec = Record(idx, off, addr, length, kind, payload=bytes(data[body: body + length]))
        else:
            raise Mc1pFormatError(f"record {idx}: unknown kind {kind} at offset {off}; cannot continue walking")
        records.append(rec)
        off = body + need
    return Container(header, records, len(data), crc32_ieee(bytes(data[HEADER_SIZE:])), len(data) - off)


# --------------------------------------------------------------------------
# Validation
# --------------------------------------------------------------------------

@dataclass(frozen=True)
class Region:
    """A named physical address range [start, end) with a usage policy."""

    name: str
    core: str  # "c0", "c1" or "shared"
    start: int
    end: int
    role: str  # "stock_image" | "patch_free" | "reserved" | "mmio"
    evidence: str = ""
    status: str = "upstream-claimed"

    def contains(self, addr: int, length: int) -> bool:
        return self.start <= addr and addr + length <= self.end

    def overlaps(self, addr: int, length: int) -> bool:
        return addr < self.end and self.start < addr + length


@dataclass(frozen=True)
class Finding:
    severity: str  # "error" | "warning" | "info"
    code: str
    message: str
    record: int | None = None

    def to_json(self) -> dict:
        d = {"severity": self.severity, "code": self.code, "message": self.message}
        if self.record is not None:
            d["record"] = self.record
        return d


@dataclass
class Report:
    findings: list[Finding] = field(default_factory=list)
    region_usage: dict[str, int] = field(default_factory=dict)

    def add(self, severity: str, code: str, message: str, record: int | None = None) -> None:
        self.findings.append(Finding(severity, code, message, record))

    @property
    def errors(self) -> list[Finding]:
        return [f for f in self.findings if f.severity == "error"]

    @property
    def warnings(self) -> list[Finding]:
        return [f for f in self.findings if f.severity == "warning"]


def _classify(regions: Iterable[Region], addr: int, length: int) -> Region | None:
    for r in regions:
        if r.contains(addr, length):
            return r
    return None


def validate(container: Container, regions: list[Region], core: str) -> Report:
    """Structural and policy validation of a parsed container.

    Policy (enforced as errors):
      * WRITE must land entirely inside a ``stock_image`` region of ``core``
        (it is a verified edit of vendor code/data).
      * WRITE_RAW and FILL must land entirely inside a ``patch_free`` region of
        ``core`` (unverified writes must never touch vendor images).
      * COPY destination must be ``patch_free`` for ``core``; COPY source must
        be inside a known region of ``core``.
      * No record may touch a ``reserved`` or ``mmio`` region.
    """
    rep = Report()
    h = container.header
    if h.magic != MAGIC:
        rep.add("error", "HDR_MAGIC", f"magic {h.magic!r} != {MAGIC!r}")
    if h.version != VERSION:
        rep.add("error", "HDR_VERSION", f"version {h.version} != {VERSION}")
    if h.flags != 0:
        rep.add("error", "HDR_FLAGS", f"flags 0x{h.flags:08X} != 0 (reserved)")
    if not container.crc_ok:
        rep.add("error", "HDR_CRC",
                f"header crc32 0x{h.crc32:08X} != computed 0x{container.computed_crc32:08X}")
    if container.trailing_bytes:
        rep.add("error", "TRAILING", f"{container.trailing_bytes} trailing bytes after last record")
    if len(container.records) != h.record_count:
        rep.add("error", "COUNT", f"parsed {len(container.records)} records, header says {h.record_count}")

    core_regions = [r for r in regions if r.core in (core, "shared")]
    dest_ranges: list[tuple[int, int, int]] = []

    for rec in container.records:
        i = rec.index
        if rec.kind not in KIND_NAMES:
            rep.add("error", "KIND", f"unknown record kind {rec.kind}", i)
            continue
        if rec.length == 0:
            rep.add("warning", "ZERO_LEN", f"{rec.kind_name} at 0x{rec.addr:08X} has zero length", i)
        if rec.addr + rec.length > ADDR_MAX:
            rep.add("error", "ADDR_WRAP", f"destination 0x{rec.addr:08X}+{rec.length} wraps 32-bit space", i)
            continue
        if rec.kind == KIND_FILL and rec.fill_pad not in (None, b"\x00\x00\x00"):
            rep.add("warning", "FILL_PAD", f"non-zero FILL padding {rec.fill_pad!r}", i)
        if rec.kind == KIND_WRITE and rec.payload is not None and rec.payload and rec.expected_crc32 is not None:
            if crc32_ieee(rec.payload) == rec.expected_crc32:
                rep.add("warning", "WRITE_NOOP",
                        f"WRITE at 0x{rec.addr:08X}: patch bytes have the same CRC as the expected original "
                        "(no-op edit or a container that was built against already-patched memory)", i)

        for r in regions:
            if r.role in ("reserved", "mmio") and r.overlaps(rec.addr, rec.length):
                rep.add("error", "RESERVED", f"{rec.kind_name} 0x{rec.addr:08X}+{rec.length} touches "
                        f"{r.role} region {r.name}", i)

        dst = _classify(core_regions, rec.addr, rec.length)
        if dst is None:
            rep.add("error", "DST_UNMAPPED",
                    f"{rec.kind_name} 0x{rec.addr:08X}..0x{rec.end:08X} is not wholly inside any known "
                    f"{core} region", i)
        else:
            rep.region_usage[dst.name] = rep.region_usage.get(dst.name, 0) + rec.length
            if rec.kind == KIND_WRITE and dst.role != "stock_image":
                rep.add("error", "WRITE_ROLE",
                        f"verified WRITE targets {dst.role} region {dst.name}; expected stock_image", i)
            if rec.kind in (KIND_WRITE_RAW, KIND_FILL, KIND_COPY) and dst.role != "patch_free":
                rep.add("error", "UNVERIFIED_OUTSIDE_FREE",
                        f"{rec.kind_name} writes {dst.role} region {dst.name} without verification", i)
            if dst.status != "verified":
                rep.add("info", "DST_EVIDENCE",
                        f"{rec.kind_name} targets {dst.name} whose usage status is '{dst.status}'", i)
        if rec.kind == KIND_COPY and rec.src_addr is not None:
            if rec.src_addr + rec.length > ADDR_MAX:
                rep.add("error", "SRC_WRAP", "COPY source wraps 32-bit space", i)
            elif _classify(core_regions, rec.src_addr, rec.length) is None:
                rep.add("error", "SRC_UNMAPPED",
                        f"COPY source 0x{rec.src_addr:08X}+{rec.length} is not inside a known {core} region", i)
        if rec.length:
            dest_ranges.append((rec.addr, rec.end, i))

    # A COPY whose source is also written by another record in the same
    # container copies either the stock or the patched bytes depending on
    # record order; flag it so the intent is documented.
    for rec in container.records:
        if rec.kind != KIND_COPY or rec.src_addr is None or not rec.length:
            continue
        s0, s1 = rec.src_addr, rec.src_addr + rec.length
        for a, e, i in dest_ranges:
            if i != rec.index and a < s1 and s0 < e:
                rep.add("warning", "COPY_SRC_MODIFIED",
                        f"COPY record {rec.index} source [0x{s0:08X},0x{s1:08X}) overlaps destination of "
                        f"record {i}; copied bytes depend on record order", rec.index)

    # Sweep: compare each range with every earlier range that is still "open"
    # (end > current start). Adjacent-only comparison would miss a long range
    # that encloses several short ones.
    dest_ranges.sort()
    open_ranges: list[tuple[int, int, int]] = []
    for a1, e1, i1 in dest_ranges:
        open_ranges = [r for r in open_ranges if r[1] > a1]
        for a0, e0, i0 in open_ranges:
            first, second = sorted((i0, i1))
            rep.add("warning", "OVERLAP",
                    f"records {first} and {second} overlap in [0x{max(a0, a1):08X},0x{min(e0, e1):08X}); "
                    "result depends on record application order", second)
        open_ranges.append((a1, e1, i1))
    return rep


def summarize(container: Container) -> dict:
    kinds: dict[str, int] = {}
    payload = 0
    for r in container.records:
        kinds[r.kind_name] = kinds.get(r.kind_name, 0) + 1
        if r.payload:
            payload += len(r.payload)
    lo = min((r.addr for r in container.records), default=None)
    hi = max((r.end for r in container.records), default=None)
    return {
        "size": container.size,
        "record_count": container.header.record_count,
        "kinds": kinds,
        "payload_bytes": payload,
        "crc32": f"0x{container.header.crc32:08X}",
        "crc_ok": container.crc_ok,
        "span": None if lo is None else [f"0x{lo:08X}", f"0x{hi:08X}"],
    }
