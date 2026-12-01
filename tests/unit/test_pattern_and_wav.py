# Copyright 2026 Twisted Genetics
#
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Unit tests for stamped test data, WAV generation and tree snapshots."""

import shutil
import tempfile
import unittest
import wave
from pathlib import Path

from tests import _paths  # noqa: F401
from tgsd import pattern, treehash, wav

KiB = 1024


class PatternTests(unittest.TestCase):
    def setUp(self):
        self._td = tempfile.TemporaryDirectory()
        self.root = Path(self._td.name)

    def tearDown(self):
        self._td.cleanup()

    def _fill(self, nbytes=3 * pattern.CHUNK, file_size=2 * pattern.CHUNK):
        return pattern.fill(self.root, file_size=file_size, max_bytes=nbytes, run_id=b"RUNID001")

    def _path(self, n):
        return self.root / pattern.DIRNAME / f"TG{n:06d}.BIN"

    def test_chunks_are_deterministic_and_self_describing(self):
        a = pattern.make_chunk(b"R" * 8, 1, 0)
        self.assertEqual(a, pattern.make_chunk(b"R" * 8, 1, 0))
        self.assertNotEqual(a, pattern.make_chunk(b"R" * 8, 2, 0))
        magic, rid, fidx, bidx, _ = pattern.STAMP.unpack_from(a, 5 * pattern.BLOCK)
        self.assertEqual((magic, rid, fidx, bidx), (pattern.MAGIC, b"R" * 8, 1, 5))

    def test_fill_then_verify_passes(self):
        res = self._fill()
        self.assertEqual(res["bytes_written"], 3 * pattern.CHUNK)
        self.assertEqual(res["files"], 2)
        self.assertEqual(pattern.verify(self.root)["result"], "PASS")

    def test_resume_extends_same_run(self):
        self._fill(nbytes=pattern.CHUNK)
        res = pattern.fill(self.root, file_size=pattern.CHUNK, max_bytes=pattern.CHUNK)
        self.assertEqual(res["files"], 2)
        self.assertEqual(pattern.verify(self.root)["result"], "PASS")

    def _corrupt(self, path, offset, data):
        with open(path, "r+b") as f:
            f.seek(offset)
            f.write(data)

    def test_diagnoses_each_failure_class(self):
        self._fill()
        f1 = self._path(1)
        # 1) payload bit flip in block 3
        self._corrupt(f1, 3 * pattern.BLOCK + 100, b"\x00\x01")
        # 2) aliasing: copy block 0 of file 2 over block 10 of file 1 (address wraparound signature)
        blk = self._path(2).read_bytes()[: pattern.BLOCK]
        self._corrupt(f1, 10 * pattern.BLOCK, blk)
        # 3) erased block
        self._corrupt(f1, 20 * pattern.BLOCK, b"\xff" * pattern.BLOCK)
        # 4) stale data from another run
        self._corrupt(f1, 30 * pattern.BLOCK, pattern.make_chunk(b"OLDRUN!!", 1, 0)[30 * pattern.BLOCK:31 * pattern.BLOCK])
        # 5) garbage
        self._corrupt(f1, 40 * pattern.BLOCK, b"\x5a" * pattern.BLOCK)
        res = pattern.verify(self.root)
        dg = res["diagnosis"]
        self.assertEqual(res["result"], "FAIL")
        self.assertEqual((dg["payload_corrupt"], dg["aliased"], dg["erased"], dg["stale"], dg["garbage"]),
                         (1, 1, 1, 1, 1))
        alias = next(e for e in dg["examples"] if e["kind"] == "aliased")
        self.assertEqual((alias["found_file_index"], alias["found_block_index"]), (2, 0))

    def test_truncated_file_detected(self):
        self._fill()
        with open(self._path(2), "r+b") as f:
            f.truncate(pattern.CHUNK // 2)
        res = pattern.verify(self.root)
        self.assertEqual(res["result"], "FAIL")
        self.assertGreater(res["diagnosis"]["short"], 0)

    def test_missing_file_detected(self):
        self._fill()
        self._path(1).unlink()
        self.assertEqual(pattern.verify(self.root)["result"], "FAIL")

    def test_refuses_mixing_runs(self):
        self._fill(nbytes=pattern.CHUNK)
        with self.assertRaises(ValueError):
            pattern.fill(self.root, max_bytes=pattern.CHUNK, run_id=b"OTHERRUN")


class WavTests(unittest.TestCase):
    def test_wavs_parse_with_stdlib_and_are_unique(self):
        with tempfile.TemporaryDirectory() as td:
            m = wav.write_set(Path(td), 3, seconds=0.1, run_id="t")
            shas = {f["sha256"] for f in m["files"]}
            self.assertEqual(len(shas), 3)
            for f in m["files"]:
                with wave.open(str(Path(td) / f["name"])) as w:
                    self.assertEqual((w.getnchannels(), w.getsampwidth(), w.getframerate()), (1, 2, 44100))
                    self.assertEqual(w.getnframes(), 4410)
            self.assertAlmostEqual(wav.tone_frequency(12), 440.0)


class TreeHashTests(unittest.TestCase):
    def test_snapshot_compare(self):
        with tempfile.TemporaryDirectory() as td:
            r = Path(td)
            (r / "ROLAND").mkdir()
            (r / "ROLAND" / "A.PRJ").write_bytes(b"one")
            (r / "B.WAV").write_bytes(b"two")
            (r / "._B.WAV").write_bytes(b"appledouble")
            s1 = treehash.snapshot(r)
            self.assertNotIn("._B.WAV", s1["files"])
            (r / "ROLAND" / "A.PRJ").write_bytes(b"changed")
            (r / "C.WAV").write_bytes(b"new")
            shutil.rmtree(r / "ROLAND")
            diff = treehash.compare(s1, treehash.snapshot(r))
            self.assertEqual(diff["added"], ["C.WAV"])
            self.assertEqual(diff["removed"], ["ROLAND/A.PRJ"])


if __name__ == "__main__":
    unittest.main()
