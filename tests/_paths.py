# Copyright 2026 Twisted Genetics
#
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Make the host-side tool packages importable from tests (no installation step)."""

import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
for p in (REPO / "tools" / "firmware-analysis", REPO / "tools" / "sd-card-testing"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

TARGET_MC101 = REPO / "mc101" / "targets" / "mc101-v1.82.json"
UPSTREAM = REPO / "third_party" / "edco-mc-107"
