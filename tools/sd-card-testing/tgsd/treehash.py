# Copyright 2026 Twisted Genetics
#
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Whole-tree SHA-256 snapshots of a mounted volume.

Used to prove "no silent data corruption": snapshot the card on a computer,
let the MC-101 use it, snapshot again, and compare — only files the test
procedure expected to change may differ.
"""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path

SKIP_DIRS = {".Spotlight-V100", ".fseventsd", ".Trashes", "System Volume Information", ".TemporaryItems"}


def snapshot(root: Path, progress=None) -> dict:
    files = {}
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        for fn in sorted(filenames):
            if fn.startswith("._"):
                continue  # macOS AppleDouble files are host artefacts
            p = Path(dirpath) / fn
            rel = p.relative_to(root).as_posix()
            h = hashlib.sha256()
            with open(p, "rb") as f:
                for blk in iter(lambda: f.read(1 << 20), b""):
                    h.update(blk)
            files[rel] = {"sha256": h.hexdigest(), "size": p.stat().st_size}
            if progress:
                progress(rel)
    return {"format": "tgsd-treehash/1", "files": files}


def compare(before: dict, after: dict) -> dict:
    b, a = before["files"], after["files"]
    added = sorted(set(a) - set(b))
    removed = sorted(set(b) - set(a))
    changed = sorted(k for k in set(a) & set(b) if a[k]["sha256"] != b[k]["sha256"])
    return {"added": added, "removed": removed, "changed": changed,
            "unchanged": len(set(a) & set(b)) - len(changed)}


def save(snap: dict, path: Path) -> None:
    path.write_text(json.dumps(snap, indent=1), encoding="utf-8")


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))
