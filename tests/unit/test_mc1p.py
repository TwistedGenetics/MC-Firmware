# Copyright 2026 Twisted Genetics
#
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Unit tests for the MC1P v2 parser/validator (tools/firmware-analysis/tgfw/mc1p.py)."""

import struct
import unittest

from tests import _paths  # noqa: F401
from tgfw import mc1p
from tgfw import target as tgt

REGIONS = [
    mc1p.Region("IMG", "c0", 0x6000_0000, 0x6010_0000, "stock_image", status="verified"),
    mc1p.Region("FREE", "c0", 0x60F8_0000, 0x6100_0000, "patch_free", status="verified"),
    mc1p.Region("RSV", "c0", 0x6010_0000, 0x60F8_0000, "reserved"),
    mc1p.Region("MMIO", "shared", 0x4000_0000, 0x5000_0000, "mmio"),
]


def build(records, version=2, flags=0, bad_crc=False, trailing=b""):
    body = b""
    for rec in records:
        kind = rec[0]
        if kind == "write":
            _, addr, exp, patch = rec
            body += struct.pack("<IHHI", addr, len(patch), 0, exp) + patch
        elif kind == "copy":
            _, addr, src, n = rec
            body += struct.pack("<IHHI", addr, n, 1, src)
        elif kind == "fill":
            _, addr, b, n = rec
            body += struct.pack("<IHHB3x", addr, n, 2, b)
        elif kind == "raw":
            _, addr, data = rec
            body += struct.pack("<IHH", addr, len(data), 3) + data
    body += trailing
    crc = mc1p.crc32_ieee(body) ^ (1 if bad_crc else 0)
    return struct.pack("<4sHHII", b"MC1P", version, len(records), flags, crc) + body


def codes(rep):
    return sorted(f.code for f in rep.findings if f.severity in ("error", "warning"))


class ParseTests(unittest.TestCase):
    def test_roundtrip_all_kinds(self):
        data = build([("write", 0x6000_0010, 0x1234, b"\x00\xbf"), ("copy", 0x60F8_0000, 0x6000_0000, 16),
                      ("fill", 0x60F8_0100, 0, 64), ("raw", 0x60F8_0200, b"\x70\x47")])
        c = mc1p.parse(data)
        self.assertTrue(c.crc_ok)
        self.assertEqual([r.kind_name for r in c.records], ["write", "copy", "fill", "write_raw"])
        self.assertEqual(c.records[0].expected_crc32, 0x1234)
        self.assertEqual(c.records[1].src_addr, 0x6000_0000)
        self.assertEqual(c.trailing_bytes, 0)
        self.assertEqual(codes(mc1p.validate(c, REGIONS, "c0")), [])

    def test_truncated_record_is_format_error(self):
        data = build([("raw", 0x60F8_0000, b"\x01\x02\x03\x04")])[:-2]
        with self.assertRaises(mc1p.Mc1pFormatError):
            mc1p.parse(data)

    def test_short_header(self):
        with self.assertRaises(mc1p.Mc1pFormatError):
            mc1p.parse(b"MC1P\x02\x00")

    def test_unknown_kind_stops_walk(self):
        data = struct.pack("<4sHHII", b"MC1P", 2, 1, 0, 0) + struct.pack("<IHH", 0x60F8_0000, 4, 9)
        with self.assertRaises(mc1p.Mc1pFormatError):
            mc1p.parse(data)


class ValidateTests(unittest.TestCase):
    def val(self, records, **kw):
        return mc1p.validate(mc1p.parse(build(records, **kw)), REGIONS, "c0")

    def test_header_problems(self):
        rep = self.val([], version=1, flags=1, bad_crc=True, trailing=b"\x00")
        self.assertEqual(codes(rep), ["HDR_CRC", "HDR_FLAGS", "HDR_VERSION", "TRAILING"])

    def test_write_must_target_stock_image(self):
        rep = self.val([("write", 0x60F8_0000, 0, b"\x00\x00")])
        self.assertIn("WRITE_ROLE", codes(rep))

    def test_raw_and_fill_must_not_touch_stock_image(self):
        rep = self.val([("raw", 0x6000_0000, b"\x00\xbf"), ("fill", 0x6000_0100, 0, 4)])
        self.assertEqual(codes(rep).count("UNVERIFIED_OUTSIDE_FREE"), 2)

    def test_reserved_and_mmio_rejected(self):
        rep = self.val([("raw", 0x6020_0000, b"\x00"), ("raw", 0x4000_0000, b"\x00")])
        self.assertEqual(codes(rep).count("RESERVED"), 2)
        self.assertEqual(codes(rep).count("UNVERIFIED_OUTSIDE_FREE"), 2)

    def test_straddling_region_boundary_is_unmapped(self):
        rep = self.val([("raw", 0x60FF_FFFE, b"\x00\x00\x00\x00")])
        self.assertIn("DST_UNMAPPED", codes(rep))

    def test_address_wrap(self):
        rep = self.val([("fill", 0xFFFF_FFF0, 0, 0x20)])
        self.assertIn("ADDR_WRAP", codes(rep))

    def test_copy_source_must_be_known(self):
        rep = self.val([("copy", 0x60F8_0000, 0x7000_0000, 16)])
        self.assertIn("SRC_UNMAPPED", codes(rep))

    def test_overlap_detects_enclosed_ranges(self):
        # one long range enclosing two short ones that do not overlap each other
        rep = self.val([("fill", 0x60F8_0000, 0, 0x40), ("raw", 0x60F8_0008, b"\x01\x02"),
                        ("raw", 0x60F8_0030, b"\x03\x04")])
        self.assertEqual(codes(rep).count("OVERLAP"), 2)

    def test_copy_source_modified(self):
        rep = self.val([("write", 0x6000_0000, 0x1, b"\x01\x02"), ("copy", 0x60F8_0000, 0x6000_0000, 8)])
        self.assertIn("COPY_SRC_MODIFIED", codes(rep))

    def test_noop_write_flagged(self):
        patch = b"\x00\xbf"
        rep = self.val([("write", 0x6000_0000, mc1p.crc32_ieee(patch), patch)])
        self.assertIn("WRITE_NOOP", codes(rep))

    def test_zero_length_and_fill_padding(self):
        data = bytearray(build([("fill", 0x60F8_0000, 0, 0)]))
        data[16 + 8 + 1] = 0xAA  # corrupt padding byte
        struct.pack_into("<I", data, 12, mc1p.crc32_ieee(bytes(data[16:])))
        rep = mc1p.validate(mc1p.parse(bytes(data)), REGIONS, "c0")
        self.assertIn("ZERO_LEN", codes(rep))
        self.assertIn("FILL_PAD", codes(rep))

    def test_other_core_regions_not_used(self):
        regions = REGIONS + [mc1p.Region("C1FREE", "c1", 0x6139_2000, 0x6160_0000, "patch_free")]
        rep = mc1p.validate(mc1p.parse(build([("raw", 0x6139_2000, b"\x00")])), regions, "c0")
        self.assertIn("DST_UNMAPPED", codes(rep))


class TargetFileTests(unittest.TestCase):
    def test_mc101_target_loads_without_overlaps(self):
        t = tgt.load(_paths.TARGET_MC101)
        self.assertEqual(t.target_id, "mc101-v1.82")
        names = {r.name for r in t.regions}
        for must in ("APP1_MAIN_IMAGE", "SDRAM0_FREE", "SDRAM1_IMAGE", "SDRAM1_FREE", "ITCM0_HI"):
            self.assertIn(must, names)
        itcm_hi = next(r for r in t.regions if r.name == "ITCM0_HI")
        self.assertEqual(itcm_hi.role, "reserved", "ITCM0_HI must stay reserved until verified (TG-009)")

    def test_overlapping_target_rejected(self):
        with self.assertRaises(ValueError):
            tgt._check_overlaps([mc1p.Region("A", "c0", 0, 10, "reserved"), mc1p.Region("B", "c0", 5, 20, "reserved")])


if __name__ == "__main__":
    unittest.main()
