#!/usr/bin/env python3
#
# Copyright 2026 Twisted Genetics
#
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Print metadata from an mc-101-boot MC1X xorpatch (header fields only).

Usage:
    python tools/firmware-analysis/xorpatch_info.py path/to/mc101-boot.xorpatch [--json]

The xorpatch is NOT vendored in this repository (docs/LICENSING_REVIEW.md §5);
point this tool at a copy obtained from the upstream repository.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from tgfw import mc1x  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("xorpatch", type=Path)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    try:
        info = mc1x.parse(args.xorpatch.read_bytes())
    except mc1x.Mc1xFormatError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if args.json:
        json.dump(info.to_json(), sys.stdout, indent=2)
        sys.stdout.write("\n")
    else:
        for k, v in info.to_json().items():
            print(f"{k:30s} {v}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
