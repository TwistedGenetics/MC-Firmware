# Copyright 2026 Twisted Genetics
#
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""tgsd — Twisted Genetics SD card capacity test toolkit (host side, stdlib only).

Read-only analysis of raw devices/images:
    blockio    sector reader for images and raw devices
    partition  MBR / GPT parsing
    fat32      FAT32 BPB/FSInfo parsing, validation, directory walk, file extents,
               geometry maths (fatgen103 sizing)
    exfat      exFAT boot-sector parsing (detection/reporting only)

Filesystem-level (mounted volume) test data:
    pattern    stamped, seeded test data: write, verify, diagnose aliasing/wraparound
    wav        deterministic test-tone WAV files for on-device import tests
    treehash   whole-tree SHA-256 snapshots for "nothing else changed" checks

Test fixtures:
    fsimage    builds sparse FAT32 disk IMAGES (regular files only) for host tests

Nothing in this package formats, partitions or writes to a raw device.
"""

__version__ = "0.1.0"
