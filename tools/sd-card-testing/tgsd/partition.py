# Copyright 2026 Twisted Genetics
#
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""MBR and GPT partition table parsing (read-only).

References: UEFI Specification (GPT header/entries, protective MBR type 0xEE);
classic MBR layout (4 x 16-byte entries at offset 446, signature 0x55AA).
"""

from __future__ import annotations

import struct
import uuid
import zlib
from dataclasses import dataclass, field

from .blockio import SECTOR, BlockReader

MBR_TYPES = {
    0x00: "empty",
    0x01: "FAT12",
    0x04: "FAT16 <32MiB",
    0x06: "FAT16",
    0x07: "exFAT/NTFS/HPFS",
    0x0B: "FAT32 (CHS)",
    0x0C: "FAT32 (LBA)",
    0x0E: "FAT16 (LBA)",
    0x0F: "extended (LBA)",
    0x05: "extended",
    0x83: "Linux",
    0xEE: "GPT protective",
    0xEF: "EFI system",
}

GPT_BASIC_DATA = uuid.UUID("EBD0A0A2-B9E5-4433-87C0-68B6B72699C7")
GPT_EFI_SYSTEM = uuid.UUID("C12A7328-F81F-11D2-BA4B-00A0C93EC93B")


@dataclass(frozen=True)
class Partition:
    index: int
    scheme: str  # "mbr" | "gpt" | "none"
    type_id: str
    type_name: str
    start_lba: int
    num_sectors: int
    name: str = ""

    @property
    def end_lba(self) -> int:
        """Exclusive end."""
        return self.start_lba + self.num_sectors


@dataclass
class PartitionTable:
    scheme: str
    partitions: list[Partition] = field(default_factory=list)
    problems: list[str] = field(default_factory=list)
    disk_signature: str | None = None


def _gpt(dev: BlockReader, table: PartitionTable) -> None:
    hdr = dev.read(1)
    if hdr[:8] != b"EFI PART":
        table.problems.append("protective MBR present but no GPT header at LBA 1")
        return
    (rev, hsize, hcrc, _r, cur, backup, first_use, last_use) = struct.unpack_from("<IIIIQQQQ", hdr, 8)
    disk_guid = uuid.UUID(bytes_le=hdr[56:72])
    entries_lba, n_entries, entry_size, entries_crc = struct.unpack_from("<QIII", hdr, 72)
    chk = bytearray(hdr[:hsize])
    chk[16:20] = b"\0\0\0\0"
    if zlib.crc32(bytes(chk)) & 0xFFFFFFFF != hcrc:
        table.problems.append("GPT header CRC32 mismatch")
    if backup >= dev.size_sectors:
        table.problems.append(f"GPT backup header LBA {backup} beyond device end {dev.size_sectors}")
    if entry_size < 128 or n_entries > 4096:
        table.problems.append(f"implausible GPT entry geometry size={entry_size} count={n_entries}")
        return
    nbytes = n_entries * entry_size
    raw = dev.read(entries_lba, (nbytes + SECTOR - 1) // SECTOR)[:nbytes]
    if zlib.crc32(raw) & 0xFFFFFFFF != entries_crc:
        table.problems.append("GPT partition entry array CRC32 mismatch")
    table.disk_signature = str(disk_guid)
    for i in range(n_entries):
        e = raw[i * entry_size:(i + 1) * entry_size]
        tguid = uuid.UUID(bytes_le=e[0:16])
        if tguid.int == 0:
            continue
        first, last = struct.unpack_from("<QQ", e, 32)
        name = e[56:128].decode("utf-16-le", errors="replace").rstrip("\0")
        tname = {GPT_BASIC_DATA: "Microsoft basic data", GPT_EFI_SYSTEM: "EFI system"}.get(tguid, "other")
        if last < first:
            table.problems.append(f"GPT entry {i}: last LBA < first LBA")
            continue
        if first < first_use or last > last_use:
            table.problems.append(f"GPT entry {i}: outside usable LBA range")
        table.partitions.append(Partition(i, "gpt", str(tguid), tname, first, last - first + 1, name))


def read_table(dev: BlockReader) -> PartitionTable:
    mbr = dev.read(0)
    if mbr[510:512] != b"\x55\xAA":
        return PartitionTable("none", problems=["no 0x55AA signature at LBA 0"])
    # A FAT volume boot record directly at LBA 0 ("superfloppy", no partition table)
    # also ends in 0x55AA; detect it by its jump instruction + BPB sanity.
    if mbr[0] in (0xEB, 0xE9) and struct.unpack_from("<H", mbr, 11)[0] in (512, 1024, 2048, 4096) \
            and mbr[13] in (1, 2, 4, 8, 16, 32, 64, 128):
        t = PartitionTable("none")
        t.partitions.append(Partition(0, "none", "-", "volume at LBA 0 (no partition table)", 0, dev.size_sectors))
        return t
    t = PartitionTable("mbr", disk_signature=f"0x{struct.unpack_from('<I', mbr, 440)[0]:08X}")
    entries = []
    for i in range(4):
        e = mbr[446 + 16 * i: 446 + 16 * (i + 1)]
        status, ptype = e[0], e[4]
        start, count = struct.unpack_from("<II", e, 8)
        if status not in (0x00, 0x80):
            t.problems.append(f"MBR entry {i}: invalid status byte 0x{status:02X}")
        if ptype == 0:
            continue
        entries.append((i, ptype, start, count))
    if any(p == 0xEE for _, p, _, _ in entries):
        t.scheme = "gpt"
        _gpt(dev, t)
        return t
    for i, ptype, start, count in entries:
        name = MBR_TYPES.get(ptype, "unknown")
        if start + count > dev.size_sectors:
            t.problems.append(f"MBR entry {i}: ends at LBA {start + count} beyond device size {dev.size_sectors}")
        t.partitions.append(Partition(i, "mbr", f"0x{ptype:02X}", name, start, count))
    # overlap check
    ps = sorted(t.partitions, key=lambda p: p.start_lba)
    for a, b in zip(ps, ps[1:]):
        if b.start_lba < a.end_lba:
            t.problems.append(f"partitions {a.index} and {b.index} overlap")
    return t
