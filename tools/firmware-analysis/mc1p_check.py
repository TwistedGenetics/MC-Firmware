#!/usr/bin/env python3
#
# Copyright 2026 Twisted Genetics
#
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Validate MC1P v2 patch containers against a firmware target memory map.

Usage:
    python tools/firmware-analysis/mc1p_check.py --target mc101/targets/mc101-v1.82.json \
        --core c0 path/to/mc107-0.pat [--json] [--strict] [--show-info]

Exit status: 0 = no errors (and no warnings with --strict), 1 = findings, 2 = unparsable.
This tool only reads files. It never applies a patch to firmware.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from tgfw import mc1p, target as tgt  # noqa: E402


def check(path: Path, target: tgt.Target, core: str) -> tuple[dict, mc1p.Report | None]:
    data = path.read_bytes()
    out: dict = {"file": str(path), "sha256": hashlib.sha256(data).hexdigest(), "core": core,
                 "target": target.target_id}
    try:
        cont = mc1p.parse(data)
    except mc1p.Mc1pFormatError as exc:
        out["parse_error"] = str(exc)
        return out, None
    rep = mc1p.validate(cont, target.regions, core)
    out["summary"] = mc1p.summarize(cont)
    out["region_usage_bytes"] = rep.region_usage
    out["findings"] = [f.to_json() for f in rep.findings]
    out["errors"] = len(rep.errors)
    out["warnings"] = len(rep.warnings)
    return out, rep


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--target", required=True, type=Path)
    ap.add_argument("--core", required=True, choices=("c0", "c1"))
    ap.add_argument("--json", action="store_true", help="emit a JSON report")
    ap.add_argument("--strict", action="store_true", help="treat warnings as failures")
    ap.add_argument("--show-info", action="store_true", help="print informational findings too")
    ap.add_argument("files", nargs="+", type=Path)
    args = ap.parse_args(argv)

    target = tgt.load(args.target)
    worst = 0
    reports = []
    for f in args.files:
        out, rep = check(f, target, args.core)
        reports.append(out)
        if rep is None:
            worst = max(worst, 2)
            continue
        if rep.errors or (args.strict and rep.warnings):
            worst = max(worst, 1)
    if args.json:
        json.dump(reports if len(reports) > 1 else reports[0], sys.stdout, indent=2)
        sys.stdout.write("\n")
        return worst
    for out in reports:
        print(f"{out['file']}  sha256={out['sha256']}")
        if "parse_error" in out:
            print(f"  PARSE ERROR: {out['parse_error']}")
            continue
        s = out["summary"]
        print(f"  {s['record_count']} records {s['kinds']}  size={s['size']}  crc_ok={s['crc_ok']}  span={s['span']}")
        print(f"  region usage: {out['region_usage_bytes']}")
        for fnd in out["findings"]:
            if fnd["severity"] == "info" and not args.show_info:
                continue
            rec = f" [rec {fnd['record']}]" if "record" in fnd else ""
            print(f"  {fnd['severity'].upper():7s} {fnd['code']}{rec}: {fnd['message']}")
        print(f"  => {out['errors']} error(s), {out['warnings']} warning(s)")
    return worst


if __name__ == "__main__":
    raise SystemExit(main())
