# Copyright 2026 Twisted Genetics
#
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Tests for the key-free ECB equality-structure fingerprint (tgfw/ecbfp.py)."""

import hashlib
import json
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tests import _paths
from tgfw import ecbfp


def toy_ecb(data: bytes) -> bytes:
    """Any injective per-8-byte-block map preserves ECB equality structure."""
    out = bytearray()
    for i in range(0, len(data), 8):
        out += hashlib.sha256(b"k" + data[i:i + 8]).digest()[:8]
    return bytes(out)


def fake_mc1x(boot_plain: bytes) -> bytes:
    enc = toy_ecb(boot_plain)
    hdr = bytearray(0xBC)
    hdr[0:4] = b"MC1X"
    struct.pack_into("<HH", hdr, 4, 2, 0)
    struct.pack_into("<I", hdr, 0xB8, len(enc))
    return bytes(hdr) + enc + b"\xFF" * 64


class EcbFingerprintTests(unittest.TestCase):
    def test_labels_and_padding(self):
        self.assertEqual(ecbfp.pad16(b"\x01" * 17), b"\x01" * 17 + b"\x00" * 15)
        data = b"A" * 8 + b"B" * 8 + b"A" * 8 + b"C" * 8
        self.assertEqual(ecbfp.canonical_labels(data), [0, 1, 0, 3])
        with self.assertRaises(ValueError):
            ecbfp.canonical_labels(b"123")

    def test_structure_survives_block_cipher(self):
        plain = ecbfp.pad16(b"\x00" * 64 + bytes(range(200)) + b"\x00" * 40 + b"\xAA" * 24)
        self.assertEqual(ecbfp.fingerprint(plain), ecbfp.fingerprint(toy_ecb(plain)))
        self.assertIsNone(ecbfp.first_structural_difference(plain, toy_ecb(plain)))

    def test_detects_layout_change_but_not_unique_block_edit(self):
        plain = ecbfp.pad16(b"\x00" * 64 + bytes(range(256)))
        moved = ecbfp.pad16(b"\x00" * 56 + bytes(range(256)) + b"\x00" * 8)
        self.assertNotEqual(ecbfp.fingerprint(plain), ecbfp.fingerprint(moved))
        edited = bytearray(plain)
        edited[100] ^= 0xFF  # inside a block that occurs once
        self.assertEqual(ecbfp.fingerprint(plain), ecbfp.fingerprint(bytes(edited)),
                         "documented limitation: unique-block edits are invisible")

    def test_cli_compare_against_pinned_file(self):
        content = b"\x00" * 128 + bytes(range(256)) * 3 + b"\x01\x02\x03"  # not a multiple of 16
        plain = ecbfp.pad16(content)
        xp = fake_mc1x(plain)
        tool = _paths.REPO / "tools/firmware-analysis/boot_fingerprint.py"
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            (td / "x.xorpatch").write_bytes(xp)
            fp = json.loads(subprocess.check_output([sys.executable, str(tool), "xorpatch", str(td / "x.xorpatch")]))
            (td / "pin.json").write_text(json.dumps({"fingerprint": fp}))
            (td / "good.bin").write_bytes(content)  # unpadded objcopy output; tool pads like xtask
            (td / "bad.bin").write_bytes(plain + b"\x00" * 16)
            good = subprocess.run([sys.executable, str(tool), "compare", str(td / "good.bin"),
                                   "--pinned", str(td / "pin.json")], capture_output=True, text=True)
            bad = subprocess.run([sys.executable, str(tool), "compare", str(td / "bad.bin"),
                                  "--pinned", str(td / "pin.json")], capture_output=True, text=True)
        self.assertEqual(good.returncode, 0, good.stdout)
        self.assertEqual(bad.returncode, 1)

    def test_cli_history_reports_every_matching_entry(self):
        content = bytes(range(256)) * 2 + b"\x00" * 64
        other = b"\x00" * 64 + bytes(range(256)) * 2
        tool = _paths.REPO / "tools/firmware-analysis/boot_fingerprint.py"
        fp_c = ecbfp.fingerprint(ecbfp.pad16(content)).to_json()
        fp_o = ecbfp.fingerprint(ecbfp.pad16(other)).to_json()
        hist = {"entries": [
            {"mc107_commit": "a" * 40, "commit_date": "d1", "subject": "s1", "fingerprint": fp_c},
            {"mc107_commit": "b" * 40, "commit_date": "d2", "subject": "s2", "fingerprint": fp_o},
            {"mc107_commit": "c" * 40, "commit_date": "d3", "subject": "s3", "fingerprint": fp_c},
            {"mc107_commit": "d" * 40, "commit_date": "d4", "subject": "v1", "fingerprint": None},
        ]}
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            (td / "h.json").write_text(json.dumps(hist))
            (td / "c.bin").write_bytes(content)
            r = subprocess.run([sys.executable, str(tool), "compare", str(td / "c.bin"),
                                "--history", str(td / "h.json")], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            got = [m["mc107_commit"][0] for m in json.loads(r.stdout)["history_matches"]]
            self.assertEqual(got, ["a", "c"])
            (td / "n.bin").write_bytes(b"\x07" * 300)
            r = subprocess.run([sys.executable, str(tool), "compare", str(td / "n.bin"),
                                "--history", str(td / "h.json")], capture_output=True, text=True)
            self.assertEqual(r.returncode, 1)
            r = subprocess.run([sys.executable, str(tool), "compare", str(td / "n.bin")],
                               capture_output=True, text=True)
            self.assertEqual(r.returncode, 2)

    def test_history_file_is_consistent_with_pinned_fingerprint(self):
        hist = json.loads((_paths.REPO / "mc101/bootloader/xorpatch_history.json").read_text())
        pin = json.loads((_paths.REPO / "mc101/bootloader/xorpatch_ecb_fingerprint.json").read_text())
        newest = hist["entries"][0]
        self.assertEqual(newest["file_sha256"], pin["source"]["file_sha256"])
        self.assertEqual(newest["fingerprint"], pin["fingerprint"])
        for e in hist["entries"]:
            if e["fingerprint"]:
                self.assertEqual(e["fingerprint"]["length"] + 0xBC + 64, e["file_size"], e["mc107_commit"])

    def test_xorpatch_reader_rejects_other_versions_and_bad_lengths(self):
        xp = bytearray(fake_mc1x(ecbfp.pad16(b"abc" * 40)))
        self.assertEqual(len(ecbfp.xorpatch_boot_payload(bytes(xp))) % 16, 0)
        v1 = bytearray(xp)
        struct.pack_into("<H", v1, 4, 1)
        with self.assertRaises(ValueError):
            ecbfp.xorpatch_boot_payload(bytes(v1))
        long = bytearray(xp)
        struct.pack_into("<I", long, 0xB8, len(xp))
        with self.assertRaises(ValueError):
            ecbfp.xorpatch_boot_payload(bytes(long))
        with self.assertRaises(ValueError):
            ecbfp.xorpatch_boot_payload(b"MC1X")

    def test_pinned_upstream_fingerprint_file(self):
        pin = json.loads((_paths.REPO / "mc101/bootloader/xorpatch_ecb_fingerprint.json").read_text())
        fp = pin["fingerprint"]
        self.assertEqual(fp["length"], 51984)
        self.assertEqual(fp["blocks"] * 8, fp["length"])
        self.assertEqual(pin["source"]["file_sha256"],
                         "0465c4decd2e01e04782eff96bbb7b7b553becd7fe6458ad05f01f563734a4de")


if __name__ == "__main__":
    unittest.main()
