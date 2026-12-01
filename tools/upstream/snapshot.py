#!/usr/bin/env python3
#
# Copyright 2026 Twisted Genetics
#
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Create or verify the lock file for the vendored upstream MC-107 snapshot.

    python tools/upstream/snapshot.py verify            # CI: every file matches the lock
    python tools/upstream/snapshot.py lock --commit SHA --commit-date ISO --upstream URL
                                                         # maintainers only, after a reviewed re-sync

The snapshot lives in third_party/edco-mc-107/ and must be a byte-exact copy of
the pinned upstream commit (minus files listed under "excluded"). Any
Twisted Genetics change to upstream code is made outside third_party/ so that
MPL-2.0 file-level obligations stay easy to audit (see UPSTREAM.md).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
SNAP = REPO / "third_party" / "edco-mc-107"
LOCK = REPO / "third_party" / "edco-mc-107.lock.json"


def file_hashes(root: Path) -> dict[str, dict]:
    out = {}
    for p in sorted(root.rglob("*")):
        if p.is_file():
            rel = p.relative_to(root).as_posix()
            data = p.read_bytes()
            out[rel] = {"sha256": hashlib.sha256(data).hexdigest(), "size": len(data)}
    return out


def cmd_verify() -> int:
    lock = json.loads(LOCK.read_text(encoding="utf-8"))
    want = lock["files"]
    have = file_hashes(SNAP)
    problems = []
    for rel, meta in want.items():
        if rel not in have:
            problems.append(f"missing: {rel}")
        elif have[rel]["sha256"] != meta["sha256"]:
            problems.append(f"modified: {rel}")
    for rel in have:
        if rel not in want:
            problems.append(f"unexpected file in snapshot: {rel}")
    for rel in lock.get("excluded", {}):
        if (SNAP / rel).exists():
            problems.append(f"excluded file present (must not be vendored): {rel}")
    if problems:
        print("upstream snapshot verification FAILED:")
        for p in problems:
            print("  " + p)
        return 1
    print(f"upstream snapshot OK: {len(want)} files match {lock['upstream']}@{lock['commit'][:12]}")
    return 0


def cmd_lock(args: argparse.Namespace) -> int:
    prev = json.loads(LOCK.read_text(encoding="utf-8")) if LOCK.exists() else {}
    lock = {
        "upstream": args.upstream,
        "commit": args.commit,
        "commit_date": args.commit_date,
        "files": file_hashes(SNAP),
        "excluded": prev.get("excluded", {}),
        "related": prev.get("related", {}),
    }
    LOCK.write_text(json.dumps(lock, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {LOCK.relative_to(REPO)} ({len(lock['files'])} files)")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("verify")
    lk = sub.add_parser("lock")
    lk.add_argument("--upstream", required=True)
    lk.add_argument("--commit", required=True)
    lk.add_argument("--commit-date", required=True)
    args = ap.parse_args(argv)
    return cmd_verify() if args.cmd == "verify" else cmd_lock(args)


if __name__ == "__main__":
    sys.exit(main())
