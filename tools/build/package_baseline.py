#!/usr/bin/env python3
#
# Copyright 2026 Twisted Genetics
#
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Deterministically package the pinned MC-107 baseline runtime patches.

Produces build/baseline/<target>/mc107-baseline-sdcard.zip containing ONLY
independently authored, source-available files:

    firmware/firmware.ini
    firmware/mc107/mc107-0.pat
    firmware/mc107/mc107-1.pat

plus build/baseline/<target>/manifest.json (SHA-256 of every input and
output, source commit, target id, tool versions).

It deliberately does NOT produce RPG69_C0A_up.bin: installing mc-101-boot
requires the product owner's own stock firmware and the upstream web patcher
(see docs/recovery/STOCK_FIRMWARE_RECOVERY.md and LICENSING_REVIEW.md §5).

Determinism: entries sorted, fixed timestamps (1980-01-01), STORE method,
fixed attributes. Running twice must give byte-identical output — CI checks.
Every .pat is validated against the target memory map before packaging; the
build fails on any validation error.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import platform
import subprocess
import sys
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "tools" / "firmware-analysis"))

from tgfw import inifile, mc1p, target as tgt  # noqa: E402

UPSTREAM = REPO / "third_party" / "edco-mc-107"
FIXED_TIME = (1980, 1, 1, 0, 0, 0)


def sha256(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def git_commit() -> str | None:
    try:
        return subprocess.check_output(["git", "-C", str(REPO), "rev-parse", "HEAD"], text=True,
                                       stderr=subprocess.DEVNULL).strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def git_dirty() -> bool | None:
    try:
        out = subprocess.check_output(["git", "-C", str(REPO), "status", "--porcelain"], text=True,
                                      stderr=subprocess.DEVNULL)
        return bool(out.strip())
    except (OSError, subprocess.CalledProcessError):
        return None


def build(out_dir: Path, target_path: Path) -> dict:
    target = tgt.load(target_path)
    lock = json.loads((REPO / "third_party" / "edco-mc-107.lock.json").read_text(encoding="utf-8"))
    ini_bytes = (UPSTREAM / "patches" / "firmware.ini").read_bytes()
    ini = inifile.parse(ini_bytes.decode("ascii"))
    if ini.problems:
        raise SystemExit(f"firmware.ini problems: {ini.problems}")
    entries = {"firmware/firmware.ini": ini_bytes}
    validation = {}
    for section, core in (("c0a", "c0"), ("c1a", "c1")):
        sd_path = ini.patch_path(section)
        name = sd_path.rsplit("/", 1)[-1]
        data = (UPSTREAM / "patches" / name).read_bytes()
        rep = mc1p.validate(mc1p.parse(data), target.regions, core)
        if rep.errors:
            raise SystemExit(f"{name}: {len(rep.errors)} validation error(s); refusing to package")
        validation[name] = {"core": core, "errors": 0, "warnings": [f.code for f in rep.warnings]}
        entries[sd_path.lstrip("/")] = data

    out_dir.mkdir(parents=True, exist_ok=True)
    zpath = out_dir / "mc107-baseline-sdcard.zip"
    with zipfile.ZipFile(zpath, "w", compression=zipfile.ZIP_STORED) as z:
        for name in sorted(entries):
            zi = zipfile.ZipInfo(name, date_time=FIXED_TIME)
            zi.create_system = 0
            zi.external_attr = 0
            z.writestr(zi, entries[name])
    manifest = {
        "schema": "tg-build-manifest/1",
        "artifact": "mc107-baseline-sdcard.zip",
        "artifact_sha256": sha256(zpath.read_bytes()),
        "target": target.target_id,
        "contents": {n: {"sha256": sha256(b), "size": len(b)} for n, b in sorted(entries.items())},
        "validation": validation,
        "upstream": {"repo": lock["upstream"], "commit": lock["commit"]},
        "source_commit": git_commit(),
        "source_dirty": git_dirty(),
        "tools": {"python": platform.python_version(), "package_baseline": "1"},
        "not_included": ["RPG69_C0A_up.bin (requires product-owner stock firmware + upstream patcher)"],
        "hardware_status": "baseline is upstream MC-107; hardware status per upstream ROADMAP, not independently verified",
    }
    (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--target", type=Path, default=REPO / "mc101" / "targets" / "mc101-v1.82.json")
    ap.add_argument("--out", type=Path, default=REPO / "build" / "baseline" / "mc101-v1.82")
    args = ap.parse_args(argv)
    m = build(args.out, args.target)
    print(f"{m['artifact']}  sha256={m['artifact_sha256']}")
    for n, meta in m["contents"].items():
        print(f"  {n:35s} {meta['sha256']}  {meta['size']} B")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
