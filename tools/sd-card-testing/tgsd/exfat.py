# Copyright 2026 Twisted Genetics
#
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""exFAT boot-sector parsing — detection and reporting only.

Reference: Microsoft exFAT file system specification, section 3.1 (Main Boot
Sector): https://learn.microsoft.com/en-us/windows/win32/fileio/exfat-specification
Field offsets used: FileSystemName 3, PartitionOffset 64, VolumeLength 72,
FatOffset 80, FatLength 84, ClusterHeapOffset 88, ClusterCount 92,
FirstClusterOfRootDirectory 96, VolumeSerialNumber 100, FileSystemRevision 104,
VolumeFlags 106, BytesPerSectorShift 108, SectorsPerClusterShift 109,
NumberOfFats 110, PercentInUse 112, BootSignature 510.
"""

from __future__ import annotations

import struct

EXFAT_NAME = b"EXFAT   "


def is_exfat(boot: bytes) -> bool:
    return boot[3:11] == EXFAT_NAME


def parse(boot: bytes) -> dict:
    if not is_exfat(boot):
        raise ValueError("not an exFAT boot sector")
    (part_off, vol_len, fat_off, fat_len, heap_off, clusters, root, serial, rev, flags,
     bps_shift, spc_shift, nfats, _drive, pct) = struct.unpack_from("<QQIIIIIIHHBBBBB", boot, 64)
    problems = []
    if any(boot[11:64]):
        problems.append("MustBeZero region (bytes 11..63) is not zero")
    if boot[510:512] != b"\x55\xAA":
        problems.append("boot signature 0x55AA missing")
    if not 9 <= bps_shift <= 12:
        problems.append(f"BytesPerSectorShift {bps_shift} outside 9..12")
    if bps_shift + spc_shift > 25:
        problems.append("cluster size exceeds 32 MiB")
    return {
        "filesystem": "exFAT",
        "partition_offset": part_off,
        "volume_length_sectors": vol_len,
        "fat_offset": fat_off,
        "fat_length": fat_len,
        "cluster_heap_offset": heap_off,
        "cluster_count": clusters,
        "root_cluster": root,
        "serial": f"0x{serial:08X}",
        "revision": f"{rev >> 8}.{rev & 0xFF:02d}",
        "volume_flags": f"0x{flags:04X}",
        "bytes_per_sector": 1 << bps_shift,
        "cluster_bytes": 1 << (bps_shift + spc_shift),
        "number_of_fats": nfats,
        "percent_in_use": None if pct == 0xFF else pct,
        "problems": problems,
    }
