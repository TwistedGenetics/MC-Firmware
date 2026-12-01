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
* Not included: `docs/mc101-boot.xorpatch` (compiled bootloader; source not public — see
  `docs/LICENSING_REVIEW.md` §5). Obtain it from the upstream repository.
* Source for the `.pat` files in the snapshot: `third_party/edco-mc-107/mc107/` and `sdk/`, plus
  RowdyVoyeur/mc101-rex `8-track/manifest/sites.json` (commit `721b088012b3f8fd85e2e421915ab6b9753f0909`).

## mc101-rex — RowdyVoyeur

* Source: https://github.com/RowdyVoyeur/mc101-rex at `721b088012b3f8fd85e2e421915ab6b9753f0909`
* Used as a documentation reference (memory map, boot chain, container formats). No files vendored.
* Licence: MPL-2.0 (repository `LICENSE`); README notice "Copyright 2026 Ed Coffey".
  The `LICENSE` file of this repository is a copy of the MPL-2.0 text from mc101-rex.

## Roland

"Roland", "MC-101", "MC-707", "ZEN-Core" are trademarks of Roland Corporation. This project is not
affiliated with or endorsed by Roland. No Roland firmware or content is included or distributed.
