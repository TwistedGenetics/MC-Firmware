#!/usr/bin/env python3
#
# Copyright 2026 Twisted Genetics
#
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Create or verify lock files for vendored upstream snapshots in third_party/.

    python tools/upstream/snapshot.py verify            # CI: every snapshot matches its lock
    python tools/upstream/snapshot.py lock --name edco-mc-101-re --upstream URL \
        --commit SHA --commit-date ISO [--tree SHA] [--subset PATH ...]
                                                         # maintainers only, after a reviewed re-sync

Each snapshot third_party/<name>/ must be a byte-exact copy of the pinned
upstream commit (optionally only a declared subset of paths), minus files listed
under "excluded" in third_party/<name>.lock.json. Twisted Genetics changes to
upstream code are made outside third_party/ so MPL-2.0 file-level obligations
stay auditable (see UPSTREAM.md).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
TP = REPO / "third_party"


def file_hashes(root: Path) -> dict[str, dict]:
    out = {}
    for p in sorted(root.rglob("*")):
        if p.is_file():
            rel = p.relative_to(root).as_posix()
            data = p.read_bytes()
            out[rel] = {"sha256": hashlib.sha256(data).hexdigest(), "size": len(data)}
    return out


def verify_one(lock_path: Path) -> list[str]:
    name = lock_path.name[: -len(".lock.json")]
    snap = TP / name
    lock = json.loads(lock_path.read_text(encoding="utf-8"))
    want = lock["files"]
    have = file_hashes(snap)
    problems = []
    for rel, meta in want.items():
        if rel not in have:
            problems.append(f"{name}: missing: {rel}")
        elif have[rel]["sha256"] != meta["sha256"]:
            problems.append(f"{name}: modified: {rel}")
    for rel in have:
        if rel not in want:
            problems.append(f"{name}: unexpected file in snapshot: {rel}")
    for rel in lock.get("excluded", {}):
        if (snap / rel).exists():
            problems.append(f"{name}: excluded file present (must not be vendored): {rel}")
    if not problems:
        print(f"snapshot OK: {name}: {len(want)} files match {lock['upstream']}@{lock['commit'][:12]}")
    return problems


def cmd_verify() -> int:
    locks = sorted(TP.glob("*.lock.json"))
    if not locks:
        print("no snapshots found")
        return 1
    problems = []
    for lk in locks:
        problems += verify_one(lk)
    if problems:
        print("upstream snapshot verification FAILED:")
        for p in problems:
            print("  " + p)
        return 1
    return 0


def cmd_lock(args: argparse.Namespace) -> int:
    lock_path = TP / f"{args.name}.lock.json"
    prev = json.loads(lock_path.read_text(encoding="utf-8")) if lock_path.exists() else {}
    lock = {
        "upstream": args.upstream,
        "commit": args.commit,
        "commit_date": args.commit_date,
    }
    if args.tree:
        lock["tree"] = args.tree
    if args.subset:
        lock["subset"] = args.subset
    lock["files"] = file_hashes(TP / args.name)
    lock["excluded"] = prev.get("excluded", {})
    lock["related"] = prev.get("related", {})
    lock_path.write_text(json.dumps(lock, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {lock_path.relative_to(REPO)} ({len(lock['files'])} files)")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("verify")
    lk = sub.add_parser("lock")
    lk.add_argument("--name", default="edco-mc-107")
    lk.add_argument("--upstream", required=True)
    lk.add_argument("--commit", required=True)
    lk.add_argument("--commit-date", required=True)
    lk.add_argument("--tree")
    lk.add_argument("--subset", nargs="*")
    args = ap.parse_args(argv)
    return cmd_verify() if args.cmd == "verify" else cmd_lock(args)


if __name__ == "__main__":
    sys.exit(main())
