# Copyright 2026 Twisted Genetics
#
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""FAT32 volume analysis (read-only) and FAT32 geometry maths.

Primary reference: Microsoft "FAT: General Overview of On-Disk Format"
(fatgen103, v1.03) — BPB field layout, FAT type determination by cluster
count, FAT size computation, FSInfo layout, long-filename entries.

Everything here reads sectors through tgsd.blockio.BlockReader; nothing writes.
"""

from __future__ import annotations

import math
import struct
from dataclasses import dataclass, field

from .blockio import SECTOR, BlockReader

FAT12_MAX_CLUSTERS = 4084  # fatgen103: < 4085 => FAT12
FAT16_MAX_CLUSTERS = 65524  # fatgen103: < 65525 => FAT16
FAT32_MAX_CLUSTERS = 0x0FFFFFF5  # cluster numbers 2..0x0FFFFFF6 (0x0FFFFFF7 = BAD)
FAT32_ENTRY_MASK = 0x0FFFFFFF
FAT32_BAD = 0x0FFFFFF7
FAT32_EOC_MIN = 0x0FFFFFF8
WIN2000_FASTFAT_MAX_CLUSTERS = 4_177_918  # documented Windows 2000 driver limit (precedent only)
FAT_MAX_DIR_ENTRIES = 65536  # 2 MiB directory limit (32-byte entries)

BOUNDARY_32GIB_LBA = (32 << 30) // SECTOR  # 67,108,864: first sector beyond 32 GiB

ATTR_READ_ONLY = 0x01
ATTR_HIDDEN = 0x02
ATTR_SYSTEM = 0x04
ATTR_VOLUME_ID = 0x08
ATTR_DIRECTORY = 0x10
ATTR_ARCHIVE = 0x20
ATTR_LFN = 0x0F


class Fat32Error(Exception):
    pass


# ---------------------------------------------------------------------------
# Geometry maths (used by the research tables and by the test image builder)
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Geometry:
    total_sectors: int
    sectors_per_cluster: int
    reserved_sectors: int
    num_fats: int
    fat_sectors: int  # per FAT
    cluster_count: int

    @property
    def cluster_bytes(self) -> int:
        return self.sectors_per_cluster * SECTOR

    @property
    def data_start(self) -> int:
        """Relative to the volume's first sector."""
        return self.reserved_sectors + self.num_fats * self.fat_sectors

    @property
    def fat_bytes(self) -> int:
        return self.fat_sectors * SECTOR

    @property
    def fat_type(self) -> str:
        if self.cluster_count <= FAT12_MAX_CLUSTERS:
            return "FAT12"
        if self.cluster_count <= FAT16_MAX_CLUSTERS:
            return "FAT16"
        return "FAT32"


def fat32_geometry(total_sectors: int, sectors_per_cluster: int, reserved_sectors: int = 32,
                   num_fats: int = 2) -> Geometry:
    """FAT size per fatgen103 'FAT Type and FAT Size' computation (FAT32 branch).

    The fatgen103 formula may over-size the FAT by a few sectors; it never
    under-sizes it, which is the property that matters for correctness.
    """
    if sectors_per_cluster not in (1, 2, 4, 8, 16, 32, 64, 128):
        raise ValueError("sectors_per_cluster must be a power of two in 1..128")
    tmp1 = total_sectors - reserved_sectors  # RootDirSectors == 0 on FAT32
    tmp2 = (256 * sectors_per_cluster + num_fats) // 2
    fatsz = (tmp1 + (tmp2 - 1)) // tmp2
    clusters = (total_sectors - reserved_sectors - num_fats * fatsz) // sectors_per_cluster
    return Geometry(total_sectors, sectors_per_cluster, reserved_sectors, num_fats, fatsz, clusters)


# ---------------------------------------------------------------------------
# Volume parsing
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Bpb:
    oem: str
    bytes_per_sector: int
    sectors_per_cluster: int
    reserved_sectors: int
    num_fats: int
    root_entry_count: int
    total_sectors_16: int
    media: int
    fat_size_16: int
    hidden_sectors: int
    total_sectors_32: int
    fat_size_32: int
    ext_flags: int
    fs_version: int
    root_cluster: int
    fsinfo_sector: int
    backup_boot_sector: int
    volume_id: int
    volume_label: str
    fs_type_label: str
    signature_ok: bool

    @classmethod
    def parse(cls, s: bytes) -> "Bpb":
        if len(s) < 512:
            raise Fat32Error("boot sector shorter than 512 bytes")
        (bps, spc, rsvd, nfats, rootent, tot16, media, fatsz16, _spt, _heads, hidden, tot32,
         fatsz32, extflags, fsver, rootclus, fsinfo, bkboot) = struct.unpack_from(
            "<HBHBHHBHHHIIIHHIHH", s, 11)
        return cls(
            oem=s[3:11].decode("ascii", "replace"),
            bytes_per_sector=bps, sectors_per_cluster=spc, reserved_sectors=rsvd, num_fats=nfats,
            root_entry_count=rootent, total_sectors_16=tot16, media=media, fat_size_16=fatsz16,
            hidden_sectors=hidden, total_sectors_32=tot32, fat_size_32=fatsz32, ext_flags=extflags,
            fs_version=fsver, root_cluster=rootclus, fsinfo_sector=fsinfo, backup_boot_sector=bkboot,
            volume_id=struct.unpack_from("<I", s, 67)[0],
            volume_label=s[71:82].decode("ascii", "replace"),
            fs_type_label=s[82:90].decode("ascii", "replace"),
            signature_ok=s[510:512] == b"\x55\xAA",
        )


@dataclass
class DirEntry:
    name: str
    short_name: str
    attr: int
    first_cluster: int
    size: int
    lfn_ok: bool = True

    @property
    def is_dir(self) -> bool:
        return bool(self.attr & ATTR_DIRECTORY)


@dataclass
class Check:
    severity: str  # error | warning | info
    code: str
    message: str


@dataclass
class FatScan:
    free_clusters: int
    used_clusters: int
    bad_clusters: int
    highest_allocated_cluster: int | None
    reserved_value_clusters: int = 0


@dataclass
class Extent:
    lba: int  # absolute device LBA
    sectors: int

    @property
    def end(self) -> int:
        return self.lba + self.sectors


def _lfn_checksum(short11: bytes) -> int:
    s = 0
    for c in short11:
        s = (((s & 1) << 7) + (s >> 1) + c) & 0xFF
    return s


def _short_name(e: bytes) -> str:
    base = bytearray(e[0:8])
    if base[0] == 0x05:
        base[0] = 0xE5
    b = base.decode("latin-1").rstrip(" ")
    x = e[8:11].decode("latin-1").rstrip(" ")
    if e[12] & 0x08:
        b = b.lower()
    if e[12] & 0x10:
        x = x.lower()
    return f"{b}.{x}" if x else b


class Fat32Volume:
    def __init__(self, dev: BlockReader, start_lba: int, partition_sectors: int | None = None):
        self.dev = dev
        self.start = start_lba
        self.partition_sectors = partition_sectors
        self.boot = dev.read(start_lba)
        self.bpb = Bpb.parse(self.boot)
        b = self.bpb
        if b.bytes_per_sector != SECTOR:
            raise Fat32Error(f"BytsPerSec={b.bytes_per_sector}; only 512 supported by this tool")
        if b.sectors_per_cluster == 0 or b.fat_size_32 == 0 or b.num_fats == 0:
            raise Fat32Error("not a FAT32 BPB (zero SecPerClus/FATSz32/NumFATs)")
        self.total = b.total_sectors_32 or b.total_sectors_16
        self.spc = b.sectors_per_cluster
        self.fat_start = start_lba + b.reserved_sectors
        mirroring = not (b.ext_flags & 0x80)
        self.active_fat = 0 if mirroring else (b.ext_flags & 0x0F)
        self.data_start = start_lba + b.reserved_sectors + b.num_fats * b.fat_size_32
        self.cluster_count = (self.total - (b.reserved_sectors + b.num_fats * b.fat_size_32)) // self.spc
        self.last_cluster = self.cluster_count + 1
        self.cluster_bytes = self.spc * SECTOR

    # -- low level ---------------------------------------------------------
    @property
    def end_lba(self) -> int:
        return self.start + self.total

    def cluster_lba(self, c: int) -> int:
        if not 2 <= c <= self.last_cluster:
            raise Fat32Error(f"cluster {c} outside 2..{self.last_cluster}")
        return self.data_start + (c - 2) * self.spc

    def fat_entry(self, n: int) -> int:
        off = n * 4
        lba = self.fat_start + self.active_fat * self.bpb.fat_size_32 + off // SECTOR
        s = self.dev.read(lba)
        return struct.unpack_from("<I", s, off % SECTOR)[0] & FAT32_ENTRY_MASK

    def chain(self, first: int, limit: int | None = None) -> list[int]:
        """Follow a cluster chain with bounds and loop detection."""
        if first == 0:
            return []
        out: list[int] = []
        seen: set[int] = set()
        c = first
        cap = limit if limit is not None else self.cluster_count
        while True:
            if not 2 <= c <= self.last_cluster:
                raise Fat32Error(f"chain from {first}: cluster {c} outside 2..{self.last_cluster}")
            if c in seen:
                raise Fat32Error(f"chain from {first}: loop at cluster {c}")
            seen.add(c)
            out.append(c)
            if len(out) > cap:
                raise Fat32Error(f"chain from {first}: longer than limit {cap}")
            nxt = self.fat_entry(c)
            if nxt >= FAT32_EOC_MIN:
                return out
            if nxt == FAT32_BAD:
                raise Fat32Error(f"chain from {first}: BAD cluster marker after {c}")
            if nxt in (0, 1):
                raise Fat32Error(f"chain from {first}: free/reserved value {nxt} after {c}")
            c = nxt

    def read_cluster(self, c: int) -> bytes:
        return self.dev.read(self.cluster_lba(c), self.spc)

    # -- directories -------------------------------------------------------
    def list_dir(self, first_cluster: int) -> list[DirEntry]:
        max_clusters = (FAT_MAX_DIR_ENTRIES * 32 + self.cluster_bytes - 1) // self.cluster_bytes
        clusters = self.chain(first_cluster, limit=max_clusters)
        entries: list[DirEntry] = []
        lfn_parts: dict[int, str] = {}
        lfn_sum: int | None = None
        for c in clusters:
            data = self.read_cluster(c)
            for off in range(0, len(data), 32):
                e = data[off:off + 32]
                if e[0] == 0x00:
                    return entries
                if e[0] == 0xE5:
                    lfn_parts, lfn_sum = {}, None
                    continue
                attr = e[11]
                if attr & 0x3F == ATTR_LFN:
                    seq = e[0] & 0x1F
                    if e[0] & 0x40:
                        lfn_parts, lfn_sum = {}, e[13]
                    raw = e[1:11] + e[14:26] + e[28:32]
                    lfn_parts[seq] = raw.decode("utf-16-le", "replace")
                    if lfn_sum is not None and e[13] != lfn_sum:
                        lfn_sum = -1  # inconsistent set
                    continue
                if attr & ATTR_VOLUME_ID:
                    lfn_parts, lfn_sum = {}, None
                    continue
                short = _short_name(e)
                name, ok = short, True
                if lfn_parts:
                    long = "".join(lfn_parts[k] for k in sorted(lfn_parts))
                    long = long.split("\x00", 1)[0]
                    ok = lfn_sum is not None and lfn_sum >= 0 and lfn_sum == _lfn_checksum(e[0:11])
                    if ok:
                        name = long
                first = (struct.unpack_from("<H", e, 20)[0] << 16) | struct.unpack_from("<H", e, 26)[0]
                size = struct.unpack_from("<I", e, 28)[0]
                entries.append(DirEntry(name, short, attr, first, size, ok))
                lfn_parts, lfn_sum = {}, None
        return entries

    def lookup(self, path: str) -> DirEntry:
        parts = [p for p in path.replace("\\", "/").split("/") if p]
        cluster = self.bpb.root_cluster
        entry = DirEntry("/", "/", ATTR_DIRECTORY, cluster, 0)
        for i, part in enumerate(parts):
            if not entry.is_dir:
                raise Fat32Error(f"{'/'.join(parts[:i])} is not a directory")
            found = None
            for e in self.list_dir(entry.first_cluster or self.bpb.root_cluster):
                if e.name.lower() == part.lower() or e.short_name.lower() == part.lower():
                    found = e
                    break
            if found is None:
                raise Fat32Error(f"not found: /{'/'.join(parts[:i + 1])}")
            entry = found
        return entry

    def walk(self, first_cluster: int | None = None, prefix: str = ""):
        """Yield (path, DirEntry) for every file and directory (depth-first)."""
        for e in self.list_dir(first_cluster or self.bpb.root_cluster):
            if e.name in (".", ".."):
                continue
            p = f"{prefix}/{e.name}"
            yield p, e
            if e.is_dir and e.first_cluster:
                yield from self.walk(e.first_cluster, p)

    def extents(self, entry: DirEntry) -> tuple[list[Extent], list[str]]:
        """Absolute LBA extents occupied by a file's data, plus problems found."""
        problems: list[str] = []
        clusters = self.chain(entry.first_cluster)
        if not entry.is_dir:
            need = math.ceil(entry.size / self.cluster_bytes) if entry.size else 0
            if len(clusters) < need:
                problems.append(f"cluster chain has {len(clusters)} clusters; size {entry.size} needs {need}")
            elif len(clusters) > need:
                problems.append(f"cluster chain has {len(clusters) - need} cluster(s) beyond file size")
                clusters = clusters[:need]
        exts: list[Extent] = []
        for c in clusters:
            lba = self.cluster_lba(c)
            if exts and exts[-1].end == lba:
                exts[-1].sectors += self.spc
            else:
                exts.append(Extent(lba, self.spc))
        return exts, problems

    # -- whole-volume ------------------------------------------------------
    def fsinfo(self) -> dict:
        s = self.dev.read(self.start + self.bpb.fsinfo_sector)
        lead, = struct.unpack_from("<I", s, 0)
        struc, free, nxt = struct.unpack_from("<III", s, 484)
        trail, = struct.unpack_from("<I", s, 508)
        return {
            "signatures_ok": lead == 0x41615252 and struc == 0x61417272 and trail == 0xAA550000,
            "free_count": free,
            "next_free": nxt,
        }

    def scan_fat(self, chunk_sectors: int = 2048, progress=None) -> FatScan:
        free = used = bad = rsv = 0
        highest = None
        total_entries = self.cluster_count + 2
        fat_lba = self.fat_start + self.active_fat * self.bpb.fat_size_32
        per = SECTOR // 4
        n_sectors = (total_entries + per - 1) // per
        idx = 0
        for s0 in range(0, n_sectors, chunk_sectors):
            cnt = min(chunk_sectors, n_sectors - s0)
            data = self.dev.read(fat_lba + s0, cnt)
            vals = struct.unpack_from(f"<{cnt * per}I", data, 0)
            for v in vals:
                if idx >= total_entries:
                    break
                if idx >= 2:
                    v &= FAT32_ENTRY_MASK
                    if v == 0:
                        free += 1
                    elif v == FAT32_BAD:
                        bad += 1
                    else:
                        used += 1
                        highest = idx
                        if v == 1:
                            rsv += 1
                idx += 1
            if progress:
                progress(min(idx, total_entries), total_entries)
        return FatScan(free, used, bad, highest, rsv)

    def validate(self, device_sectors: int | None = None) -> list[Check]:
        b = self.bpb
        out: list[Check] = []

        def add(sev: str, code: str, msg: str) -> None:
            out.append(Check(sev, code, msg))

        if not b.signature_ok:
            add("error", "BOOT_SIG", "boot sector lacks 0x55AA signature")
        if b.root_entry_count or b.total_sectors_16 or b.fat_size_16:
            add("error", "NOT_FAT32_BPB", "RootEntCnt/TotSec16/FATSz16 must all be 0 on FAT32")
        if b.fs_version != 0:
            add("warning", "FSVER", f"BPB_FSVer=0x{b.fs_version:04X}; spec-compliant drivers refuse non-zero")
        if self.cluster_bytes > 32 * 1024:
            add("warning", "CLUSTER_64K",
                f"cluster size {self.cluster_bytes // 1024} KiB > 32 KiB; fatgen103 says such volumes "
                "are not supported by many implementations")
        if self.cluster_count <= FAT16_MAX_CLUSTERS:
            add("error", "COUNT_NOT_FAT32",
                f"{self.cluster_count} clusters: by fatgen103 rules this volume is "
                f"{'FAT12' if self.cluster_count <= FAT12_MAX_CLUSTERS else 'FAT16'}, not FAT32")
        if self.cluster_count > FAT32_MAX_CLUSTERS:
            add("error", "COUNT_TOO_MANY", f"{self.cluster_count} clusters exceeds FAT32 maximum {FAT32_MAX_CLUSTERS}")
        if self.cluster_count > WIN2000_FASTFAT_MAX_CLUSTERS:
            add("info", "COUNT_IMPL_LIMIT",
                f"{self.cluster_count:,} clusters exceeds 4,177,918 — the documented Windows 2000 fastfat limit. "
                "Not a FAT32 limit, but evidence that implementations impose their own caps; test explicitly.")
        if b.fat_size_32 * SECTOR // 4 < self.cluster_count + 2:
            add("error", "FAT_TOO_SMALL", "FAT cannot hold an entry for every cluster")
        if not 2 <= b.root_cluster <= self.last_cluster:
            add("error", "ROOT_CLUSTER", f"root cluster {b.root_cluster} out of range")
        if b.hidden_sectors != self.start:
            add("warning", "HIDDEN_SECTORS",
                f"BPB_HiddSec={b.hidden_sectors} but volume starts at LBA {self.start}; "
                "drivers that trust HiddSec would mis-address the volume")
        if self.partition_sectors is not None:
            if self.total > self.partition_sectors:
                add("error", "VOLUME_EXCEEDS_PARTITION",
                    f"TotSec32={self.total} > partition size {self.partition_sectors}: writes could land outside the partition")
            elif self.total < self.partition_sectors:
                add("info", "PARTITION_TAIL_UNUSED",
                    f"{self.partition_sectors - self.total} partition sector(s) beyond the volume are unused")
        if device_sectors is not None and self.end_lba > device_sectors:
            add("error", "VOLUME_EXCEEDS_DEVICE", f"volume ends at LBA {self.end_lba} beyond device size {device_sectors}")
        try:
            fi = self.fsinfo()
            if not fi["signatures_ok"]:
                add("warning", "FSINFO_SIG", "FSInfo signatures invalid")
            if fi["free_count"] != 0xFFFFFFFF and fi["free_count"] > self.cluster_count:
                add("warning", "FSINFO_FREE", f"FSInfo free count {fi['free_count']} > cluster count")
            if fi["next_free"] != 0xFFFFFFFF and not 2 <= fi["next_free"] <= self.last_cluster:
                add("warning", "FSINFO_NEXT", f"FSInfo next-free hint {fi['next_free']} out of range")
        except (ValueError, OSError) as exc:
            add("warning", "FSINFO_READ", f"cannot read FSInfo: {exc}")
        if b.backup_boot_sector:
            try:
                if self.dev.read(self.start + b.backup_boot_sector) != self.boot:
                    add("warning", "BACKUP_BOOT_DIFFERS", "backup boot sector differs from primary")
            except (ValueError, OSError):
                add("warning", "BACKUP_BOOT_READ", "cannot read backup boot sector")
        align = (self.data_start * SECTOR) & -(self.data_start * SECTOR) if self.data_start else 0
        add("info", "DATA_ALIGNMENT", f"data region starts at absolute LBA {self.data_start} "
            f"(aligned to {min(align, 1 << 30) // 1024} KiB)")
        if self.end_lba > BOUNDARY_32GIB_LBA:
            add("info", "BEYOND_32GIB",
                f"volume extends beyond the 32 GiB boundary (absolute LBA {BOUNDARY_32GIB_LBA:,}); "
                f"first cluster beyond it is {self.first_cluster_at_or_after(BOUNDARY_32GIB_LBA)}")
        if self.end_lba > 0xFFFFFFFF:
            add("warning", "LBA_EXCEEDS_U32", "volume extends past LBA 2^32-1; 32-bit sector numbers overflow")
        return out

    def first_cluster_at_or_after(self, lba: int) -> int | None:
        if lba <= self.data_start:
            return 2
        c = 2 + math.ceil((lba - self.data_start) / self.spc)
        return c if c <= self.last_cluster else None
