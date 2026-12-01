# Copyright 2026 Twisted Genetics
#
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Twisted Genetics MC-Firmware host-side firmware analysis library.

Pure Python standard library only (no third-party dependencies) so that the
same code runs unmodified on macOS, Windows and Linux and in CI.

Modules:
    mc1p    -- MC1P v2 patch container parser and structural validator.
    mc1x    -- MC1X v2 bootloader xorpatch header parser (header only).
    target  -- Firmware target definitions (memory regions, expected hashes).
    inifile -- Minimal parser for mc-101-boot ``firmware.ini``.
"""

__all__ = ["mc1p", "mc1x", "target", "inifile"]
