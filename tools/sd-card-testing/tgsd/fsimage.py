# Copyright 2026 Twisted Genetics
#
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Build sparse FAT32 disk IMAGES for host-side tests and simulations.

Purpose: exercise the read-only analysers (partition/fat32/locate) against
volumes of any size — 64 GiB, 256 GiB, 2 TiB — without real cards and
without third-party tools (mkfs.fat is not assumed to exist).

Safety: refuses any path that is not a new or existing *regular file*. This
module must never be pointed at a block device; it is not a formatter for
real cards (use the OS procedures in research/fat32/LARGE_FAT32_FORMATTING.md).

Layout produced (fatgen103-conformant):
    LBA 0                 MBR, one partition (type 0x0C) at `part_start`
    part_start + 0        boot sector (BPB), + 1 FSInfo, + 6 backup boot, + 7 backup FSInfo
    part_start + rsvd     FAT #1, FAT #2 (mirrored)
    data region           root directory at cluster 2
"""

from __future__ import annotations

import math
import os
import stat
import struct
from dataclasses import dataclass, field

from .blockio import SECTOR
from .fat32 import FAT16_MAX_CLUSTERS, FAT32_MAX_CLUSTERS, fat32_geometry

EOC = 0x0FFFFFFF


def _lfn_checksum(short11: bytes) -> int:
    s = 0
    for c in short11:
        s = (((s & 1) << 7) + (s >> 1) + c) & 0xFF
    return s


@dataclass
class Fat32Image:
    path: str
    size_bytes: int
    cluster_bytes: int = 32 * 1024
    part_start: int = 8192  # 4 MiB alignment
    reserved: int = 32
    num_fats: int = 2
    label: str = "TGSDTEST"
    volume_id: int = 0x54475344  # "TGSD"
    _next_free: int = field(default=3, init=False)
    _used: int = field(default=1, init=False)
    _dir_fill: dict = field(default_factory=dict, init=False)

    def __post_init__(self) -> None:
        if os.path.exists(self.path) and not stat.S_ISREG(os.stat(self.path).st_mode):
            raise ValueError(f"{self.path} is not a regular file; refusing (images only)")
        if self.cluster_bytes % SECTOR or self.cluster_bytes // SECTOR not in (1, 2, 4, 8, 16, 32, 64, 128):
            raise ValueError("cluster_bytes must be 512 * power-of-two up to 64 KiB")
        total = self.size_bytes // SECTOR
        self.vol_sectors = total - self.part_start
        if self.vol_sectors > 0xFFFFFFFF:
            raise ValueError("volume larger than 2^32-1 sectors cannot be described by BPB_TotSec32")
        self.spc = self.cluster_bytes // SECTOR
        self.geo = fat32_geometry(self.vol_sectors, self.spc, self.reserved, self.num_fats)
        if self.geo.cluster_count <= FAT16_MAX_CLUSTERS or self.geo.cluster_count > FAT32_MAX_CLUSTERS:
            raise ValueError(f"{self.geo.cluster_count} clusters is not a valid FAT32 volume; change size/cluster")
        self.fat_start = self.part_start + self.reserved
        self.data_start = self.part_start + self.geo.data_start
        self.last_cluster = self.geo.cluster_count + 1
        with open(self.path, "wb") as f:
            f.truncate(self.size_bytes)  # sparse on filesystems that support it
        self._write_mbr()
        self._write_boot()
        self._set_fat(0, 0x0FFFFFF8)
        self._set_fat(1, 0x0FFFFFFF)
        self._set_fat(2, EOC)  # root directory
        self._dir_fill[2] = 0
        if self.label:
            name = self.label.upper().ljust(11)[:11].encode("ascii")
            self._add_raw_dir_entry(2, name + bytes([0x08]) + bytes(20))
        self._write_fsinfo()

    # -- raw IO ------------------------------------------------------------
    def _pwrite(self, lba: int, data: bytes, offset: int = 0) -> None:
        with open(self.path, "r+b") as f:
            f.seek(lba * SECTOR + offset)
            f.write(data)

    def _pread(self, lba: int, n: int) -> bytes:
        with open(self.path, "rb") as f:
            f.seek(lba * SECTOR)
            return f.read(n)

    def cluster_lba(self, c: int) -> int:
        return self.data_start + (c - 2) * self.spc

    def _set_fat(self, n: int, value: int) -> None:
        for i in range(self.num_fats):
            lba = self.fat_start + i * self.geo.fat_sectors + (n * 4) // SECTOR
            self._pwrite(lba, struct.pack("<I", value & 0x0FFFFFFF), (n * 4) % SECTOR)

    # -- metadata ----------------------------------------------------------
    def _write_mbr(self) -> None:
        mbr = bytearray(SECTOR)
        struct.pack_into("<I", mbr, 440, 0x54470001)
        e = bytearray(16)
        e[0] = 0x00
        e[1:4] = b"\xFE\xFF\xFF"  # CHS "beyond 8 GiB" markers
        e[4] = 0x0C
        e[5:8] = b"\xFE\xFF\xFF"
        struct.pack_into("<II", e, 8, self.part_start, self.vol_sectors)
        mbr[446:462] = e
        mbr[510:512] = b"\x55\xAA"
        self._pwrite(0, bytes(mbr))

    def _boot_sector(self) -> bytes:
        s = bytearray(SECTOR)
        s[0:3] = b"\xEB\x58\x90"
        s[3:11] = b"TGSDIMG "
        struct.pack_into("<HBHBHHBHHHIIIHHIHH", s, 11,
                         SECTOR, self.spc, self.reserved, self.num_fats, 0, 0, 0xF8, 0, 63, 255,
                         self.part_start, self.vol_sectors, self.geo.fat_sectors, 0, 0, 2, 1, 6)
        s[64] = 0x80
        s[66] = 0x29
        struct.pack_into("<I", s, 67, self.volume_id)
        s[71:82] = self.label.upper().ljust(11)[:11].encode("ascii")
        s[82:90] = b"FAT32   "
        s[510:512] = b"\x55\xAA"
        return bytes(s)

    def _write_boot(self) -> None:
        b = self._boot_sector()
        self._pwrite(self.part_start, b)
        self._pwrite(self.part_start + 6, b)

    def _write_fsinfo(self) -> None:
        s = bytearray(SECTOR)
        struct.pack_into("<I", s, 0, 0x41615252)
        struct.pack_into("<III", s, 484, 0x61417272, self.geo.cluster_count - self._used, self._next_free)
        struct.pack_into("<I", s, 508, 0xAA550000)
        self._pwrite(self.part_start + 1, bytes(s))
        self._pwrite(self.part_start + 7, bytes(s))

    # -- allocation and directory entries -----------------------------------
    def _alloc(self, n: int, at: int | None) -> int:
        start = self._next_free if at is None else at
        if start < 3 or start + n - 1 > self.last_cluster:
            raise ValueError(f"cannot allocate {n} clusters at {start}")
        for i in range(n):
            self._set_fat(start + i, EOC if i == n - 1 else start + i + 1)
        self._used += n
        self._next_free = max(self._next_free, start + n)
        return start

    def _add_raw_dir_entry(self, dir_cluster: int, entry32: bytes) -> None:
        used = self._dir_fill.get(dir_cluster, 0)
        if (used + 1) * 32 > self.cluster_bytes:
            raise ValueError("test image builder supports single-cluster directories only")
        self._pwrite(self.cluster_lba(dir_cluster), entry32, used * 32)
        self._dir_fill[dir_cluster] = used + 1

    def _add_entry(self, dir_cluster: int, name: str, attr: int, first: int, size: int) -> None:
        base, _, ext = name.upper().partition(".")
        short = base[:8].ljust(8).encode("ascii") + ext[:3].ljust(3).encode("ascii")
        is_83 = name == name.upper() and len(base) <= 8 and len(ext) <= 3 and "." not in ext
        if not is_83:
            short = (base[:6] + "~1").ljust(8)[:8].encode("ascii") + ext[:3].ljust(3).encode("ascii")
            chk = _lfn_checksum(short)
            units = name.encode("utf-16-le")
            chars = [units[i:i + 2] for i in range(0, len(units), 2)] + [b"\x00\x00"]
            while len(chars) % 13:
                chars.append(b"\xFF\xFF")
            parts = [chars[i:i + 13] for i in range(0, len(chars), 13)]
            for seq in range(len(parts), 0, -1):
                p = parts[seq - 1]
                e = bytearray(32)
                e[0] = seq | (0x40 if seq == len(parts) else 0)
                e[1:11] = b"".join(p[0:5])
                e[11] = 0x0F
                e[13] = chk
                e[14:26] = b"".join(p[5:11])
                e[28:32] = b"".join(p[11:13])
                self._add_raw_dir_entry(dir_cluster, bytes(e))
        e = bytearray(32)
        e[0:11] = short
        e[11] = attr
        struct.pack_into("<H", e, 20, first >> 16)
        struct.pack_into("<H", e, 26, first & 0xFFFF)
        struct.pack_into("<I", e, 28, size)
        self._add_raw_dir_entry(dir_cluster, bytes(e))

    def mkdir(self, name: str, parent: int = 2, at_cluster: int | None = None) -> int:
        c = self._alloc(1, at_cluster)
        self._dir_fill[c] = 0
        dot = bytearray(32)
        dot[0:11] = b".          "
        dot[11] = 0x10
        struct.pack_into("<H", dot, 20, c >> 16)
        struct.pack_into("<H", dot, 26, c & 0xFFFF)
        self._add_raw_dir_entry(c, bytes(dot))
        dd = bytearray(32)
        dd[0:11] = b"..         "
        dd[11] = 0x10
        p = 0 if parent == 2 else parent
        struct.pack_into("<H", dd, 20, p >> 16)
        struct.pack_into("<H", dd, 26, p & 0xFFFF)
        self._add_raw_dir_entry(c, bytes(dd))
        self._add_entry(parent, name, 0x10, c, 0)
        self._write_fsinfo()
        return c

    def add_file(self, name: str, data: bytes, parent: int = 2, at_cluster: int | None = None,
                 fragment_every: int | None = None) -> int:
        """Add a file; contiguous unless fragment_every=N (leave a 1-cluster gap every N clusters)."""
        n = max(1, math.ceil(len(data) / self.cluster_bytes)) if data else 0
        if n == 0:
            self._add_entry(parent, name, 0x20, 0, 0)
            return 0
        clusters: list[int] = []
        cur = self._next_free if at_cluster is None else at_cluster
        while len(clusters) < n:
            clusters.append(cur)
            cur += 1
            if fragment_every and len(clusters) % fragment_every == 0:
                cur += 1  # gap
        if clusters[-1] > self.last_cluster:
            raise ValueError("file does not fit")
        for i, c in enumerate(clusters):
            self._set_fat(c, EOC if i == n - 1 else clusters[i + 1])
            chunk = data[i * self.cluster_bytes:(i + 1) * self.cluster_bytes]
            self._pwrite(self.cluster_lba(c), chunk)
        self._used += n
        self._next_free = max(self._next_free, clusters[-1] + 1)
        self._add_entry(parent, name, 0x20, clusters[0], len(data))
        self._write_fsinfo()
        return clusters[0]

    def corrupt_fat_entry(self, n: int, value: int, fat_index: int = 0) -> None:
        """Test helper: write a raw FAT entry into a single FAT copy."""
        lba = self.fat_start + fat_index * self.geo.fat_sectors + (n * 4) // SECTOR
        self._pwrite(lba, struct.pack("<I", value), (n * 4) % SECTOR)
