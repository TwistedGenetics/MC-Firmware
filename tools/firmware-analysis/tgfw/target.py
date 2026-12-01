# Copyright 2026 Twisted Genetics
#
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Firmware target definitions (JSON) — loader and helpers.

A target file (e.g. mc101/targets/mc101-v1.82.json) records, for exactly one
device + stock firmware version:
  * which stock files are expected and any known hashes (with provenance);
  * the physical memory regions patches may read/write, each with a role,
    evidence pointer and evidence status.

Evidence status vocabulary (also used in docs):
  verified          -- independently verified by this project with recorded evidence
  hardware-observed -- observed on hardware by upstream or product owner, not
                       independently analysed
  upstream-claimed  -- stated by upstream documentation/source only
  unverified        -- explicitly flagged by upstream as needing verification
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from .mc1p import Region

ROLES = ("stock_image", "patch_free", "reserved", "mmio")
STATUSES = ("verified", "hardware-observed", "upstream-claimed", "unverified")


@dataclass(frozen=True)
class Target:
    target_id: str
    device: str
    firmware_version: str
    regions: list[Region]
    raw: dict

    def regions_for(self, core: str) -> list[Region]:
        return [r for r in self.regions if r.core in (core, "shared")]


def _int(v) -> int:
    return int(v, 0) if isinstance(v, str) else int(v)


def load(path: str | Path) -> Target:
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    regions = []
    for r in raw["memory_regions"]:
        role = r["role"]
        status = r.get("status", "upstream-claimed")
        if role not in ROLES:
            raise ValueError(f"region {r['name']}: unknown role {role}")
        if status not in STATUSES:
            raise ValueError(f"region {r['name']}: unknown status {status}")
        start, end = _int(r["start"]), _int(r["end"])
        if not start < end:
            raise ValueError(f"region {r['name']}: empty or inverted range")
        regions.append(Region(r["name"], r["core"], start, end, role, r.get("evidence", ""), status))
    _check_overlaps(regions)
    return Target(raw["target_id"], raw["device"], raw["firmware_version"], regions, raw)


def _check_overlaps(regions: list[Region]) -> None:
    by_core: dict[str, list[Region]] = {}
    for r in regions:
        by_core.setdefault(r.core, []).append(r)
    for core, rs in by_core.items():
        rs = sorted(rs, key=lambda x: x.start)
        for a, b in zip(rs, rs[1:]):
            if b.start < a.end:
                raise ValueError(f"target regions overlap on {core}: {a.name} and {b.name}")
