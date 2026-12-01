# Copyright 2026 Twisted Genetics
#
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Unit tests for tgsd partition/FAT32 analysis using sparse synthetic images.

The images are sparse files: a 2 TB image occupies only a few hundred KiB
on disk, so these run anywhere CI runs. On filesystems without sparse-file
support the large-image tests are skipped.
"""

import os
import struct
import tempfile
import unittest
from pathlib import Path

from tests import _paths  # noqa: F401
from tgsd import exfat, fat32, fsimage, partition
from tgsd.blockio import SECTOR, BlockReader

GB = 10**9


def sparse_supported(tmp: Path) -> bool:
    if os.name == "nt":
        return False  # NTFS needs explicit sparse flags; skip rather than allocate terabytes
    p = tmp / "probe.img"
    with open(p, "wb") as f:
        f.truncate(1 << 32)
    try:
        st = os.stat(p)
        blocks = getattr(st, "st_blocks", None)
        return blocks is not None and blocks * 512 < (1 << 24)
    finally:
        p.unlink()


class ImageCase(unittest.TestCase):
    def setUp(self):
        self._td = tempfile.TemporaryDirectory()
        self.tmp = Path(self._td.name)
        if not sparse_supported(self.tmp):
            self.skipTest("filesystem does not support sparse files")

    def tearDown(self):
        self._td.cleanup()

    def volume(self, path):
        dev = BlockReader(str(path))
        self.addCleanup(dev.close)
        t = partition.read_table(dev)
        p = t.partitions[0]
        return dev, t, fat32.Fat32Volume(dev, p.start_lba, p.num_sectors)


class GeometryTests(unittest.TestCase):
    def test_fat_never_too_small(self):
        for size in (33 * GB, 64 * GB, 128 * GB, 256 * GB, 512 * GB, 10**12, 2 * 10**12):
            for spc in (64, 128):
                g = fat32.fat32_geometry(size // SECTOR - 8192, spc)
                self.assertGreaterEqual(g.fat_sectors * SECTOR // 4, g.cluster_count + 2)
                self.assertEqual(g.fat_type, "FAT32")

    def test_2tb_at_32k_is_valid_fat32(self):
        g = fat32.fat32_geometry(2 * 10**12 // SECTOR - 8192, 64)
        self.assertLessEqual(g.cluster_count, fat32.FAT32_MAX_CLUSTERS)

    def test_small_volume_with_big_clusters_is_not_fat32(self):
        g = fat32.fat32_geometry(1 * GB // SECTOR, 64)
        self.assertEqual(g.fat_type, "FAT16")

    def test_bad_cluster_size(self):
        with self.assertRaises(ValueError):
            fat32.fat32_geometry(10**8, 3)


class ImageRoundTripTests(ImageCase):
    def test_64gb_file_beyond_boundary(self):
        img = fsimage.Fat32Image(str(self.tmp / "a.img"), 64 * GB)
        d = img.mkdir("ROLAND")
        target = 2 + -(-(fat32.BOUNDARY_32GIB_LBA - img.data_start) // img.spc)
        img.add_file("PROJ.PRJ", b"P" * 70000, parent=d, at_cluster=target)
        img.add_file("Long Name Sample.wav", bytes(range(256)) * 300, parent=d, fragment_every=1)
        dev, table, vol = self.volume(self.tmp / "a.img")
        self.assertEqual(table.scheme, "mbr")
        self.assertEqual(table.partitions[0].type_id, "0x0C")
        checks = {c.code: c for c in vol.validate(dev.size_sectors)}
        self.assertFalse([c for c in checks.values() if c.severity == "error"], checks)
        self.assertIn("BEYOND_32GIB", checks)
        e = vol.lookup("/roland/proj.prj")  # case-insensitive lookup
        exts, problems = vol.extents(e)
        self.assertEqual(problems, [])
        self.assertEqual(len(exts), 1)
        self.assertGreaterEqual(exts[0].lba, fat32.BOUNDARY_32GIB_LBA)
        self.assertEqual(dev.read(exts[0].lba)[:4], b"PPPP")
        e2 = vol.lookup("ROLAND/Long Name Sample.wav")
        self.assertTrue(e2.lfn_ok)
        exts2, _ = vol.extents(e2)
        self.assertGreater(len(exts2), 1, "fragmented file must produce several extents")
        data = b"".join(dev.read(x.lba, x.sectors) for x in exts2)[: e2.size]
        self.assertEqual(data, bytes(range(256)) * 300)

    def test_walk_and_usage_scan(self):
        img = fsimage.Fat32Image(str(self.tmp / "b.img"), 40 * GB)
        img.add_file("A.BIN", b"a" * 5)
        sub = img.mkdir("SUB")
        img.add_file("B.BIN", b"b" * 40000, parent=sub)
        _, _, vol = self.volume(self.tmp / "b.img")
        paths = sorted(p for p, _ in vol.walk())
        self.assertEqual(paths, ["/A.BIN", "/SUB", "/SUB/B.BIN"])
        scan = vol.scan_fat()
        # root + A.BIN + SUB + B.BIN(2 clusters @32K) = 5 used clusters
        self.assertEqual(scan.used_clusters, 5)
        self.assertEqual(scan.free_clusters, vol.cluster_count - 5)
        self.assertEqual(vol.fsinfo()["free_count"], scan.free_clusters)

    def test_chain_loop_and_out_of_range_detected(self):
        img = fsimage.Fat32Image(str(self.tmp / "c.img"), 40 * GB)
        c = img.add_file("LOOP.BIN", b"x" * 100000)
        img.corrupt_fat_entry(c + 1, c)  # second cluster points back to first
        img.add_file("WILD.BIN", b"y" * 10)
        wild = img._next_free - 1
        img.corrupt_fat_entry(wild, 0x0FFFFFF0)  # beyond last cluster, not EOC
        _, _, vol = self.volume(self.tmp / "c.img")
        with self.assertRaisesRegex(fat32.Fat32Error, "loop"):
            vol.extents(vol.lookup("LOOP.BIN"))
        with self.assertRaisesRegex(fat32.Fat32Error, "outside"):
            vol.extents(vol.lookup("WILD.BIN"))

    def test_short_chain_reported(self):
        img = fsimage.Fat32Image(str(self.tmp / "d.img"), 40 * GB)
        c = img.add_file("SHORT.BIN", b"z" * 100000)  # 4 clusters
        img.corrupt_fat_entry(c + 1, 0x0FFFFFFF)  # end chain after 2 clusters
        _, _, vol = self.volume(self.tmp / "d.img")
        _, problems = vol.extents(vol.lookup("SHORT.BIN"))
        self.assertTrue(any("needs 4" in p for p in problems), problems)

    def test_2tb_image_geometry(self):
        img = fsimage.Fat32Image(str(self.tmp / "e.img"), 2 * 10**12)
        dev, _, vol = self.volume(self.tmp / "e.img")
        self.assertEqual(vol.cluster_count, img.geo.cluster_count)
        codes = {c.code for c in vol.validate(dev.size_sectors)}
        self.assertIn("COUNT_IMPL_LIMIT", codes)
        self.assertNotIn("LBA_EXCEEDS_U32", codes)

    def test_volume_exceeding_partition_is_error(self):
        p = self.tmp / "f.img"
        fsimage.Fat32Image(str(p), 40 * GB)
        with open(p, "r+b") as f:  # shrink the MBR partition by 1 MiB
            f.seek(446 + 12)
            n = struct.unpack("<I", f.read(4))[0]
            f.seek(446 + 12)
            f.write(struct.pack("<I", n - 2048))
        dev, _, vol = self.volume(p)
        codes = {c.code for c in vol.validate(dev.size_sectors)}
        self.assertIn("VOLUME_EXCEEDS_PARTITION", codes)

    def test_refuses_non_regular_file(self):
        if not os.path.exists("/dev/null"):
            self.skipTest("no /dev/null")
        with self.assertRaises(ValueError):
            fsimage.Fat32Image("/dev/null", 40 * GB)


class PartitionTests(unittest.TestCase):
    def test_superfloppy_and_missing_signature(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "sf.img"
            boot = bytearray(SECTOR * 8)
            boot[0:3] = b"\xEB\x58\x90"
            struct.pack_into("<HB", boot, 11, 512, 64)
            boot[510:512] = b"\x55\xAA"
            p.write_bytes(bytes(boot))
            with BlockReader(str(p)) as dev:
                t = partition.read_table(dev)
                self.assertEqual(t.scheme, "none")
            p.write_bytes(bytes(SECTOR * 8))
            with BlockReader(str(p)) as dev:
                self.assertIn("no 0x55AA", partition.read_table(dev).problems[0])

    def test_gpt_protective_without_header(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "g.img"
            mbr = bytearray(SECTOR * 64)
            mbr[446 + 4] = 0xEE
            struct.pack_into("<II", mbr, 446 + 8, 1, 63)
            mbr[510:512] = b"\x55\xAA"
            p.write_bytes(bytes(mbr))
            with BlockReader(str(p)) as dev:
                t = partition.read_table(dev)
                self.assertEqual(t.scheme, "gpt")
                self.assertTrue(any("no GPT header" in x for x in t.problems))


class ExfatTests(unittest.TestCase):
    def test_parse_synthetic_boot_sector(self):
        b = bytearray(512)
        b[0:3] = b"\xEB\x76\x90"
        b[3:11] = exfat.EXFAT_NAME
        struct.pack_into("<QQIIIIIIHHBBBBB", b, 64, 32768, 250_000_000, 2048, 30_000, 32768, 1_952_000, 5,
                         0x1234, 0x0100, 0, 9, 8, 1, 0x80, 0xFF)
        b[510:512] = b"\x55\xAA"
        info = exfat.parse(bytes(b))
        self.assertEqual(info["cluster_bytes"], 128 * 1024)
        self.assertEqual(info["revision"], "1.00")
        self.assertEqual(info["problems"], [])
        self.assertIsNone(info["percent_in_use"])


if __name__ == "__main__":
    unittest.main()
