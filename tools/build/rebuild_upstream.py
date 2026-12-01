#!/usr/bin/env python3
#
# Copyright 2026 Twisted Genetics
#
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Attempt a from-source rebuild of the pinned upstream MC-107 patches and
compare the result with the pinned baseline hashes.

STATUS: written but NOT YET EXECUTED by this project — the prerequisites
below were unavailable in the development environment (see
docs/engineering/CHATGPT_HANDOVER.md). Treat results as the first real test.

Upstream's mc107/build.py expects this workspace layout (it is not runnable
from the upstream repository alone — audit finding A-04):

    <ws>/mc-107/                                            the upstream repo
    <ws>/vendor/mc101_sys_v182/extracts/RPG69_C0A/App1_Main_decrypted.bin
    <ws>/vendor/mc101_sys_v182/extracts/RPG69_C1A/sdram1.bin
    <ws>/external/mc101-rex-8track/8-track/manifest/sites.json

Prerequisites (product owner, local machine only — never commit these files):
  * App1_Main_decrypted.bin — requires decrypting the stock RPG69_C0A with
    RowdyVoyeur/mc101-rex tools, which in turn requires a dump of the MC-101
    boot ROM (a hardware procedure). See docs/LICENSING_REVIEW.md §6 and
    issue TG-016 BEFORE doing this.
  * sdram1.bin — extracted from the unencrypted stock RPG69_C1A_up.bin with
    mc101-rex tools/unpack_roland_update.py.
  * mc101-rex 8-track/manifest/sites.json at the pinned mc101-rex commit.
  * arm-none-eabi-{gcc,as,ld,objcopy,nm} on PATH and the Python 'capstone'
    module (upstream does not pin versions; record yours in the output).

Usage:
    python tools/build/rebuild_upstream.py --app1 PATH --sdram1 PATH --sites PATH [--keep]
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
UPSTREAM = REPO / "third_party" / "edco-mc-107"
TOOLS = ["arm-none-eabi-gcc", "arm-none-eabi-as", "arm-none-eabi-ld", "arm-none-eabi-objcopy", "arm-none-eabi-nm"]


def tool_versions() -> dict:
    out = {}
    for t in TOOLS:
        path = shutil.which(t)
        if not path:
            out[t] = None
            continue
        try:
            out[t] = subprocess.check_output([t, "--version"], text=True).splitlines()[0]
        except (OSError, subprocess.CalledProcessError) as exc:
            out[t] = f"error: {exc}"
    spec = importlib.util.find_spec("capstone")
    if spec is None:
        out["capstone"] = None
    else:
        import capstone  # type: ignore
        out["capstone"] = getattr(capstone, "__version__", "unknown")
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--app1", type=Path, required=True, help="App1_Main_decrypted.bin (stock v1.82)")
    ap.add_argument("--sdram1", type=Path, required=True, help="sdram1.bin from stock RPG69_C1A_up.bin")
    ap.add_argument("--sites", type=Path, required=True, help="mc101-rex 8-track/manifest/sites.json")
    ap.add_argument("--keep", action="store_true", help="keep the temporary workspace")
    args = ap.parse_args(argv)

    versions = tool_versions()
    missing = [k for k, v in versions.items() if v is None]
    if missing:
        print(f"missing prerequisites: {', '.join(missing)}", file=sys.stderr)
        return 2
    for p in (args.app1, args.sdram1, args.sites):
        if not p.is_file():
            print(f"not a file: {p}", file=sys.stderr)
            return 2

    lock = json.loads((REPO / "third_party" / "edco-mc-107.lock.json").read_text(encoding="utf-8"))
    ws = Path(tempfile.mkdtemp(prefix="tg-upstream-rebuild-"))
    try:
        shutil.copytree(UPSTREAM, ws / "mc-107")
        c0a = ws / "vendor/mc101_sys_v182/extracts/RPG69_C0A"
        c1a = ws / "vendor/mc101_sys_v182/extracts/RPG69_C1A"
        rex = ws / "external/mc101-rex-8track/8-track/manifest"
        for d in (c0a, c1a, rex):
            d.mkdir(parents=True)
        shutil.copyfile(args.app1, c0a / "App1_Main_decrypted.bin")
        shutil.copyfile(args.sdram1, c1a / "sdram1.bin")
        shutil.copyfile(args.sites, rex / "sites.json")
        r = subprocess.run([sys.executable, "mc-107/mc107/build.py"], cwd=ws, capture_output=True, text=True)
        print(r.stdout)
        if r.returncode:
            print(r.stderr, file=sys.stderr)
            print("upstream build FAILED", file=sys.stderr)
            return 1
        report = {"tools": versions, "inputs": {}, "outputs": {}}
        for p in (args.app1, args.sdram1, args.sites):
            report["inputs"][p.name] = hashlib.sha256(p.read_bytes()).hexdigest()
        ok = True
        for name in ("mc107-0.pat", "mc107-1.pat"):
            got = hashlib.sha256((ws / "mc-107/patches" / name).read_bytes()).hexdigest()
            want = lock["files"][f"patches/{name}"]["sha256"]
            report["outputs"][name] = {"rebuilt": got, "pinned": want, "match": got == want}
            ok &= got == want
        print(json.dumps(report, indent=2))
        print("REPRODUCED" if ok else "NOT REPRODUCED (record toolchain versions and investigate; see TG-003)")
        return 0 if ok else 1
    finally:
        if args.keep:
            print(f"workspace kept at {ws}")
        else:
            shutil.rmtree(ws, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())
