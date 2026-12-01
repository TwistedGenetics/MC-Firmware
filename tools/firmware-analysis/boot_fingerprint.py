#!/usr/bin/env python3
#
# Copyright 2026 Twisted Genetics
#
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Compare a rebuilt mc101-boot.bin with the distributed MC1X payload, key-free.

    # fingerprint of the distributed payload (from the upstream xorpatch)
    python tools/firmware-analysis/boot_fingerprint.py xorpatch mc101-boot.xorpatch

    # compare a rebuilt flat binary against the pinned fingerprint
    python tools/firmware-analysis/boot_fingerprint.py compare mc101-boot.bin \
        --pinned mc101/bootloader/xorpatch_ecb_fingerprint.json

See tgfw/ecbfp.py for what a match does and does not prove.
Exit status of `compare`: 0 consistent, 1 different.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from tgfw import ecbfp  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    x = sub.add_parser("xorpatch")
    x.add_argument("file", type=Path)
    c = sub.add_parser("compare")
    c.add_argument("bin", type=Path, help="rebuilt mc101-boot.bin (flat objcopy output)")
    c.add_argument("--pinned", type=Path, required=True)
    args = ap.parse_args(argv)

    if args.cmd == "xorpatch":
        fp = ecbfp.fingerprint(ecbfp.xorpatch_boot_payload(args.file.read_bytes()))
        print(json.dumps(fp.to_json(), indent=2))
        return 0

    pinned = json.loads(args.pinned.read_text(encoding="utf-8"))["fingerprint"]
    cand = ecbfp.pad16(args.bin.read_bytes())
    fp = ecbfp.fingerprint(cand).to_json()
    same_len = fp["length"] == pinned["length"]
    same_struct = fp["structure_sha256"] == pinned["structure_sha256"]
    result = "CONSISTENT" if same_len and same_struct else "DIFFERENT"
    print(json.dumps({"candidate": fp, "pinned": pinned, "length_match": same_len,
                      "structure_match": same_struct, "result": result,
                      "note": "CONSISTENT means same length and same ECB block-equality pattern; "
                              "it does not prove byte identity"}, indent=2))
    return 0 if result == "CONSISTENT" else 1


if __name__ == "__main__":
    raise SystemExit(main())
