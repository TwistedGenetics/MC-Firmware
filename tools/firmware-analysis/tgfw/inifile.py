# Copyright 2026 Twisted Genetics
#
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Model of mc-101-boot's ``/firmware/firmware.ini`` parser, plus strict checks.

Reference implementation (now public): edco/mc-101-re @ 69bf1f0,
``mc-101-boot/shared/src/firmware_cfg.rs`` L263-277 (``PathBuf96::from_str``),
L301-313 (``push_patch``), L330-397 (``FirmwareConfig::parse``, ``strip_comment``),
and ``mc-101-boot/core0/src/main.rs`` L67 (4,096-byte ``INI_BUF``).

``parse`` reproduces what the bootloader would *use*. Everything the
bootloader would silently ignore or drop is reported in ``problems`` so our
packaging never ships a file whose effect differs from its text:

* sections other than [c0a]/[c1a] (case-insensitive) are ignored;
* lines without '=' are ignored; keys other than image/firmware/patch are ignored;
* '#' and ';' start a comment unless inside double quotes;
* ``patch =`` takes a comma-separated list and may repeat; only the first
  four patches per core are kept (MAX_PATCHES_PER_CORE = 4) — the rest are
  dropped silently;
* a path is trimmed, may be wrapped in double quotes, has leading '/' removed,
  and is dropped silently if empty, longer than 96 bytes, or containing '..'
  or a backslash;
* a file larger than 4,096 bytes is not read at all: the bootloader then boots
  stock App1_Main with no patches (main.rs L233).
"""

from __future__ import annotations

from dataclasses import dataclass, field

MAX_PATH_LEN = 96
MAX_PATCHES_PER_CORE = 4
INI_BUF_LEN = 4096


@dataclass
class CoreConfig:
    image: str | None = None
    patches: list[str] = field(default_factory=list)


@dataclass
class FirmwareIni:
    c0a: CoreConfig = field(default_factory=CoreConfig)
    c1a: CoreConfig = field(default_factory=CoreConfig)
    problems: list[str] = field(default_factory=list)

    def patch_path(self, section: str) -> str | None:
        """First patch of a core, with the leading '/' the file uses (for packaging)."""
        core = {"c0a": self.c0a, "c1a": self.c1a}[section]
        return "/" + core.patches[0] if core.patches else None


def _strip_comment(line: str) -> str:
    in_quotes = False
    for i, ch in enumerate(line):
        if ch == '"':
            in_quotes = not in_quotes
        elif not in_quotes and ch in "#;":
            return line[:i]
    return line


def _path(raw: str) -> str | None:
    s = raw.strip()
    if len(s) >= 2 and s.startswith('"') and s.endswith('"'):
        s = s[1:-1]
    s = s.strip().lstrip("/")
    if not s or len(s.encode("utf-8")) > MAX_PATH_LEN or ".." in s or "\\" in s:
        return None
    return s


def parse(text: str, size_bytes: int | None = None) -> FirmwareIni:
    ini = FirmwareIni()
    size = size_bytes if size_bytes is not None else len(text.encode("utf-8"))
    if size > INI_BUF_LEN:
        ini.problems.append(f"file is {size} bytes; bootloader reads at most {INI_BUF_LEN} and would "
                            "ignore the whole file (stock boot, no patches)")
    section = None
    for lineno, raw in enumerate(text.splitlines(), 1):
        line = _strip_comment(raw).strip()
        if not line:
            continue
        if line.startswith("[") and line.endswith("]"):
            name = line[1:-1].strip().lower()
            section = name if name in ("c0a", "c1a") else None
            if section is None:
                ini.problems.append(f"line {lineno}: section [{name}] is ignored by the bootloader")
            continue
        if "=" not in line:
            ini.problems.append(f"line {lineno}: no '=' — ignored by the bootloader: {raw!r}")
            continue
        key, val = (p.strip() for p in line.split("=", 1))
        if section is None:
            ini.problems.append(f"line {lineno}: key outside [c0a]/[c1a] — ignored")
            continue
        core = getattr(ini, section)
        k = key.lower()
        if k in ("image", "firmware"):
            if not val:
                continue
            p = _path(val)
            if p is None:
                ini.problems.append(f"line {lineno}: image path {val!r} is invalid and silently dropped")
                continue
            if core.image is not None:
                ini.problems.append(f"line {lineno}: second image for [{section}] overrides the first")
            core.image = p
        elif k == "patch":
            for item in val.split(","):
                p = _path(item)
                if p is None:
                    ini.problems.append(f"line {lineno}: patch path {item.strip()!r} is invalid and silently dropped")
                    continue
                if len(core.patches) >= MAX_PATCHES_PER_CORE:
                    ini.problems.append(f"line {lineno}: [{section}] patch {p!r} exceeds the "
                                        f"{MAX_PATCHES_PER_CORE}-patch limit and is silently dropped")
                    continue
                if not p.lower().endswith(".pat"):
                    ini.problems.append(f"line {lineno}: patch {p!r} does not end in .pat")
                core.patches.append(p)
        else:
            ini.problems.append(f"line {lineno}: unknown key {key!r} — ignored by the bootloader")
    return ini
