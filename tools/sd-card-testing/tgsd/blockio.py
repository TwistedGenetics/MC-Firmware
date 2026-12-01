# Copyright 2026 Twisted Genetics
#
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Read-only 512-byte-sector access to disk images and raw devices.

Raw device paths (examples):
    Linux   /dev/sdX  or /dev/mmcblkN           (needs read permission, usually root)
    macOS   /dev/rdiskN                           (sudo; unmount first: diskutil unmountDisk)
    Windows \\\\.\\PhysicalDriveN                 (Administrator)

Reads are always whole, aligned sectors, which raw devices on macOS and
Windows require. The handle is opened read-only; there is no write method.
"""

from __future__ import annotations

import io
import os

SECTOR = 512


class BlockReader:
    def __init__(self, path: str, size_sectors: int | None = None, cache_sectors: int = 4096):
        self.path = path
        # buffering=0: raw unbuffered reads so that sector alignment is preserved.
        self._f = open(path, "rb", buffering=0)  # noqa: SIM115 — closed in close()
        self._size = size_sectors if size_sectors is not None else self._detect_size()
        self._cache: dict[int, bytes] = {}
        self._cache_limit = cache_sectors

    def _detect_size(self) -> int:
        try:
            end = self._f.seek(0, io.SEEK_END)
        except OSError:
            end = 0
        self._f.seek(0)
        if end <= 0:
            # Some raw devices (notably macOS /dev/rdisk*) report 0 here.
            raise OSError(
                f"cannot determine size of {self.path}; pass size_sectors (CLI: --device-sectors)")
        return end // SECTOR

    @property
    def size_sectors(self) -> int:
        return self._size

    def read(self, lba: int, count: int = 1) -> bytes:
        if lba < 0 or count < 0 or lba + count > self._size:
            raise ValueError(f"read beyond device: lba={lba} count={count} size={self._size}")
        if count == 1 and lba in self._cache:
            return self._cache[lba]
        self._f.seek(lba * SECTOR)
        want = count * SECTOR
        chunks = []
        got = 0
        while got < want:
            b = self._f.read(want - got)
            if not b:
                raise OSError(f"short read at lba {lba}: got {got} of {want} bytes")
            chunks.append(b)
            got += len(b)
        data = b"".join(chunks)
        if count == 1:
            if len(self._cache) >= self._cache_limit:
                self._cache.clear()
            self._cache[lba] = data
        return data

    def close(self) -> None:
        self._f.close()

    def __enter__(self) -> "BlockReader":
        return self

    def __exit__(self, *exc) -> None:
        self.close()


def is_regular_file(path: str) -> bool:
    try:
        import stat
        return stat.S_ISREG(os.stat(path).st_mode)
    except OSError:
        return False
