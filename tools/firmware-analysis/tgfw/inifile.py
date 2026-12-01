# Copyright 2026 Twisted Genetics
#
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Minimal, strict parser for mc-101-boot ``firmware.ini``.

The real parser lives in mc-101-boot (``shared/src/firmware_cfg.rs``), whose
source is not public. Upstream ROADMAP.md names a host test
``parse_firmware_ini_both_cores``; the only grammar evidence available is the
shipped file itself::

    [c0a]
    patch = /firmware/mc107/mc107-0.pat

    [c1a]
    patch = /firmware/mc107/mc107-1.pat

This parser accepts exactly that shape and reports anything else, so that our
packaging never emits a file whose interpretation by the bootloader is a guess.
"""

from __future__ import annotations

from dataclasses import dataclass, field

KNOWN_SECTIONS = ("c0a", "c1a")
KNOWN_KEYS = ("patch",)


@dataclass
class FirmwareIni:
    sections: dict[str, dict[str, str]] = field(default_factory=dict)
    problems: list[str] = field(default_factory=list)

    def patch_path(self, section: str) -> str | None:
        return self.sections.get(section, {}).get("patch")


def parse(text: str) -> FirmwareIni:
    ini = FirmwareIni()
    current: str | None = None
    for lineno, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith(("#", ";")):
            continue
        if line.startswith("[") and line.endswith("]"):
            current = line[1:-1].strip()
            if current not in KNOWN_SECTIONS:
                ini.problems.append(f"line {lineno}: unknown section [{current}]")
            if current in ini.sections:
                ini.problems.append(f"line {lineno}: duplicate section [{current}]")
            ini.sections.setdefault(current, {})
            continue
        if "=" not in line:
            ini.problems.append(f"line {lineno}: not 'key = value': {raw!r}")
            continue
        if current is None:
            ini.problems.append(f"line {lineno}: key outside any section")
            continue
        key, value = (p.strip() for p in line.split("=", 1))
        if key not in KNOWN_KEYS:
            ini.problems.append(f"line {lineno}: unknown key {key!r}")
        if key in ini.sections[current]:
            ini.problems.append(f"line {lineno}: duplicate key {key!r} in [{current}]")
        if key == "patch":
            if not value.startswith("/"):
                ini.problems.append(f"line {lineno}: patch path {value!r} is not absolute")
            if not value.lower().endswith(".pat"):
                ini.problems.append(f"line {lineno}: patch path {value!r} does not end in .pat")
            if any(ord(c) > 0x7E or ord(c) < 0x20 for c in value):
                ini.problems.append(f"line {lineno}: non-ASCII or control character in path")
        ini.sections[current][key] = value
    return ini
