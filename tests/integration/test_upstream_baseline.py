# Copyright 2026 Twisted Genetics
#
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Integration tests pinning the upstream MC-107 baseline (edco/mc-107 @ 7dbdc11).

These tests encode facts established in docs/audits/MC107_UPSTREAM_ENGINEERING_AUDIT.md.
If upstream is re-synced, a failure here is the signal to re-audit — never
"fix" a test by editing the expected values without updating the audit.
"""

import hashlib
import json
import subprocess
import sys
import unittest

from tests import _paths
from tgfw import inifile, mc1p
from tgfw import target as tgt

LOCK = _paths.REPO / "third_party" / "edco-mc-107.lock.json"

EXPECTED = {
    # file: (sha256, records, size, kinds)
    "patches/mc107-0.pat": ("473dee19b8feb3bebbf84bcb992fd425e1a93dea5f3bb9ac1f80d3f8410a1cb8", 102, 18484,
                            {"write": 85, "write_raw": 14, "fill": 3}),
    "patches/mc107-1.pat": ("5297b3b2cf97082875b5b97fdb66949d002e1676ba4a4a48c579ec3093a20e95", 49, 712,
                            {"write": 31, "write_raw": 10, "copy": 7, "fill": 1}),
}


class SnapshotTests(unittest.TestCase):
    def test_snapshot_matches_lock(self):
        r = subprocess.run([sys.executable, str(_paths.REPO / "tools/upstream/snapshot.py"), "verify"],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_lock_pins_commit_and_excludes_bootloader_binary(self):
        lock = json.loads(LOCK.read_text())
        self.assertEqual(lock["commit"], "7dbdc11c28d535cdaf7a873857be19dea8a0e925")
        self.assertIn("docs/mc101-boot.xorpatch", lock["excluded"])
        self.assertFalse((_paths.UPSTREAM / "docs" / "mc101-boot.xorpatch").exists())

    def test_docs_and_patches_copies_identical(self):
        for name in ("mc107-0.pat", "mc107-1.pat", "firmware.ini"):
            self.assertEqual((_paths.UPSTREAM / "docs" / name).read_bytes(),
                             (_paths.UPSTREAM / "patches" / name).read_bytes(), name)


class PatchBaselineTests(unittest.TestCase):
    target = tgt.load(_paths.TARGET_MC101)

    def check(self, rel, core):
        data = (_paths.UPSTREAM / rel).read_bytes()
        sha, nrec, size, kinds = EXPECTED[rel]
        self.assertEqual(hashlib.sha256(data).hexdigest(), sha)
        c = mc1p.parse(data)
        self.assertTrue(c.crc_ok)
        self.assertEqual(c.header.record_count, nrec)
        self.assertEqual(c.size, size)
        self.assertEqual(mc1p.summarize(c)["kinds"], kinds)
        return mc1p.validate(c, self.target.regions, core)

    def test_core0_patch_has_no_errors_or_warnings(self):
        rep = self.check("patches/mc107-0.pat", "c0")
        self.assertEqual([f.code for f in rep.errors + rep.warnings], [])
        self.assertEqual(set(rep.region_usage), {"SDRAM0_FREE", "APP1_MAIN_IMAGE"})

    def test_core1_patch_only_known_intentional_overlaps(self):
        rep = self.check("patches/mc107-1.pat", "c1")
        self.assertEqual(rep.errors, [])
        # 5 x (32-byte COPY of the Track-4 template + 2 WRITE_RAW slot IDs inside it) — build.py step 3
        self.assertEqual([f.code for f in rep.warnings], ["OVERLAP"] * 10)
        self.assertEqual(set(rep.region_usage), {"MC107_C1_DSP_RELOC", "SDRAM1_IMAGE"})

    def test_upstream_roadmap_size_claims_are_stale(self):
        """Audit finding A-03: ROADMAP.md states 91 records / 17,900 bytes for mc107-0.pat."""
        roadmap = (_paths.UPSTREAM / "ROADMAP.md").read_text(encoding="utf-8")
        self.assertIn("`91` records, `17,900` bytes", roadmap)
        self.assertNotEqual(EXPECTED["patches/mc107-0.pat"][1], 91)

    def test_firmware_ini(self):
        ini = inifile.parse((_paths.UPSTREAM / "patches" / "firmware.ini").read_text())
        self.assertEqual(ini.problems, [])
        self.assertEqual(ini.patch_path("c0a"), "/firmware/mc107/mc107-0.pat")
        self.assertEqual(ini.patch_path("c1a"), "/firmware/mc107/mc107-1.pat")

    def test_firmware_ini_strictness(self):
        # mirrors mc-101-boot firmware_cfg.rs: silent drops become reported problems
        ini = inifile.parse("[c0a]\npatch = firmware/x.bin\n[c2]\nfoo=1\n")
        self.assertEqual(ini.c0a.patches, ["firmware/x.bin"])
        self.assertEqual(len(ini.problems), 3)  # not .pat, ignored section, key outside section

    def test_firmware_ini_bootloader_grammar(self):
        text = ("[C0A] ; case-insensitive section\n"
                "PATCH = \"/a.pat\", b.pat ,c.pat\n"
                "patch = d.pat, e.pat   # fifth is dropped\n"
                "patch = ../evil.pat\n"
                "image = /fw/app.bin\n"
                "[c1a]\n"
                "patch=" + "x" * 97 + ".pat\n")
        ini = inifile.parse(text)
        self.assertEqual(ini.c0a.patches, ["a.pat", "b.pat", "c.pat", "d.pat"])
        self.assertEqual(ini.c0a.image, "fw/app.bin")
        self.assertEqual(ini.c1a.patches, [])
        joined = " | ".join(ini.problems)
        self.assertIn("4-patch limit", joined)
        self.assertIn("'../evil.pat' is invalid", joined)
        self.assertEqual(sum("silently dropped" in p for p in ini.problems), 3)

    def test_firmware_ini_size_limit(self):
        ini = inifile.parse("[c0a]\npatch = a.pat\n" + "#" * 5000 + "\n")
        self.assertTrue(any("4096" in p for p in ini.problems))


class CliTests(unittest.TestCase):
    def run_tool(self, *args):
        return subprocess.run([sys.executable, *map(str, args)], capture_output=True, text=True)

    def test_mc1p_check_exit_codes(self):
        tool = _paths.REPO / "tools/firmware-analysis/mc1p_check.py"
        ok = self.run_tool(tool, "--target", _paths.TARGET_MC101, "--core", "c0",
                           _paths.UPSTREAM / "patches/mc107-0.pat")
        self.assertEqual(ok.returncode, 0, ok.stdout)
        strict = self.run_tool(tool, "--target", _paths.TARGET_MC101, "--core", "c1", "--strict",
                               _paths.UPSTREAM / "patches/mc107-1.pat")
        self.assertEqual(strict.returncode, 1)
        wrong_core = self.run_tool(tool, "--target", _paths.TARGET_MC101, "--core", "c1",
                                   _paths.UPSTREAM / "patches/mc107-0.pat")
        self.assertEqual(wrong_core.returncode, 1, "a Core 0 patch validated as Core 1 must fail")

    def test_sdcap_geometry_json(self):
        r = self.run_tool(_paths.REPO / "tools/sd-card-testing/sdcap.py", "geometry", "--sizes", "256GB",
                          "--cluster-kib", "32", "--json")
        self.assertEqual(r.returncode, 0, r.stderr)
        row = json.loads(r.stdout)[0]
        self.assertTrue(row["valid_fat32"])
        self.assertTrue(row["over_win2000_cluster_cap"])


if __name__ == "__main__":
    unittest.main()
