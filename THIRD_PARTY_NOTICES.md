# Third-Party Notices

## MC-107 — Ed Coffey (and contributors)

* Source: https://github.com/edco/mc-107 at commit `7dbdc11c28d535cdaf7a873857be19dea8a0e925`
* Location here: `third_party/edco-mc-107/` (byte-exact; per-file SHA-256 in `third_party/edco-mc-107.lock.json`)
* Licence: Mozilla Public License 2.0 (https://mozilla.org/MPL/2.0/; full text in `LICENSE`).
  Files carrying "Copyright 2026 Ed Coffey" + MPL-2.0 notice: `sdk/mkpatch.py`, `sdk/ld/*.ld`,
  `mc107/build.py`, `mc107/gen_mc107.py`, `docs/index.html`. Upstream README: "Ed Coffey's original
  code in this repository is licensed under the Mozilla Public License 2.0 (MPL-2.0)".
* `mc107/src/sample_chop.c` and `mc107/src/button_nav.c` are attributed by the upstream README to
  **RowdyVoyeur** (https://github.com/RowdyVoyeur/mc101-rex, whose repository licence is MPL-2.0).
  The files carry no notice; licence and copyright holder are being confirmed (issue TG-005).
* Modifications by Twisted Genetics: **none** (snapshot is unmodified).
* Not included: `docs/mc101-boot.xorpatch` (compiled, encrypted bootloader; see
  `docs/LICENSING_REVIEW.md` §5.2). Obtain it from the upstream repository. Its probable source is
  the mc-101-re snapshot below (TG-001).
* Source for the `.pat` files in the snapshot: `third_party/edco-mc-107/mc107/` and `sdk/`, plus
  RowdyVoyeur/mc101-rex `8-track/manifest/sites.json` (commit `721b088012b3f8fd85e2e421915ab6b9753f0909`).

## mc-101-re / mc-101-boot — Ed Coffey

* Source: https://github.com/edco/mc-101-re at commit `69bf1f0797e69bafe645642e071059c2e1dc710d`
  (tree `1d7c57d6ffc9ba70d9065f7aff5c67917b5bd88e`)
* Location here: `third_party/edco-mc-101-re/` (`LICENSE`, `README.md`, `mc-101-boot/` byte-exact;
  per-file SHA-256 in `third_party/edco-mc-101-re.lock.json`)
* Licence: Mozilla Public License 2.0 (repository `LICENSE`, identical to ours; every crate declares
  `MPL-2.0`). README notice: "Copyright 2026 Ed Coffey".
* Not included: `mc-101-boot/xtask/` (host packager with 3DES/key-derivation code; see
  `docs/LICENSING_REVIEW.md` §5.1) and the rest of the repository (`mc-1r1/`, `docs/`, …).
* Modifications by Twisted Genetics: **none**.
* Short expressions from `mc-101-boot/core0/src/sd.rs`, `msc.rs` and `main.rs` are transcribed, with
  attribution, into `tests/rust/bootloader_capacity.rs` (MPL-2.0).

## embedded-sdmmc-rs — Rust Embedded Community

* Source: https://github.com/rust-embedded-community/embedded-sdmmc-rs, tag `v0.10.0`
  (`10edd5a9d4c5ce6a9a4a474c9893fbda0d8fcf2a`), and develop commit `03adea3`
* Use: short expressions from `embedded-sdmmc/src/fat/volume.rs` transcribed into
  `tests/rust/bootloader_capacity.rs`; also a dependency of mc-101-boot (built only in CI).
* Licence: MIT OR Apache-2.0; used here under the MIT licence:

```
Copyright (c) 2018-2024 Jonathan 'theJPster' Pallant and the Rust Embedded Community developers
Copyright (c) 2011-2018 Bill Greiman

Permission is hereby granted, free of charge, to any
person obtaining a copy of this software and associated
documentation files (the "Software"), to deal in the
Software without restriction, including without
limitation the rights to use, copy, modify, merge,
publish, distribute, sublicense, and/or sell copies of
the Software, and to permit persons to whom the Software
is furnished to do so, subject to the following
conditions:

The above copyright notice and this permission notice
shall be included in all copies or substantial portions
of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF
ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED
TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A
PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT
SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY
CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION
OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR
IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER
DEALINGS IN THE SOFTWARE.
```

## soobrosa/mc101-firmware-re

* https://github.com/soobrosa/mc101-firmware-re @ `800241673bc0db59b4f67ba9579f3ecf38029b63`.
  **No licence.** Consulted as a reference only; nothing is included (TG-030).

## mc101-rex — RowdyVoyeur

* Source: https://github.com/RowdyVoyeur/mc101-rex at `721b088012b3f8fd85e2e421915ab6b9753f0909`
* Used as a documentation reference (memory map, boot chain, container formats). No files vendored.
* Licence: MPL-2.0 (repository `LICENSE`); README notice "Copyright 2026 Ed Coffey".
  The `LICENSE` file of this repository is a copy of the MPL-2.0 text from mc101-rex.

## Roland

"Roland", "MC-101", "MC-707", "ZEN-Core" are trademarks of Roland Corporation. This project is not
affiliated with or endorsed by Roland. No Roland firmware or content is included or distributed.
