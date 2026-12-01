# Licensing Review

| | |
|---|---|
| **Date** | 2026-12-01 |
| **Prepared by** | Claude Code — this is an engineering record, **not legal advice**. Points marked ⚖ need the product owner's decision, and where money, distribution or legal exposure is involved, a qualified adviser's. |
| **Upstream reviewed** | edco/mc-107 @ `7dbdc11`; RowdyVoyeur/mc101-rex @ `721b088` |

## 1. This repository's own licence ⚖

`LICENSE` contains the Mozilla Public License 2.0 text (copied from RowdyVoyeur/mc101-rex;
SHA-256 `fab3dd6bdab226f1c08630b1dd917e11fcb4ec5e1e020e2c16f83a0a13863e85`, 16,726 bytes — to be
compared once against the canonical text at https://mozilla.org/MPL/2.0/).

MPL-2.0 was chosen as the **default** for original Twisted Genetics files because (a) upstream
code we build on is MPL-2.0, (b) MPL is file-level copyleft, so mixing our files with upstream
files needs no relicensing, and (c) it keeps the door open to combining with other licences.
**The product owner should confirm this choice before the first public release.**

Every new source file must start with the MPL-2.0 Exhibit A notice and a copyright line, e.g.:

```
/* Copyright 2026 Twisted Genetics
 *
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */
```

All host-side tools and tests added in the foundation commit carry this notice.

## 2. Upstream file-by-file

| Upstream file | Licence evidence | Copyright | Vendored? | Notes |
|---|---|---|---|---|
| `sdk/mkpatch.py` | MPL-2.0 header | Ed Coffey 2026 | yes, verbatim | |
| `sdk/ld/c0-itcm.ld`, `c0-sdram.ld`, `c1-itcm.ld`, `c1-sdram.ld`, `stock_c0.ld` | MPL-2.0 header | Ed Coffey 2026 | yes | `stock_c0.ld` lists addresses of Roland functions — facts about the firmware, no Roland code |
| `mc107/build.py`, `mc107/gen_mc107.py` | MPL-2.0 header | Ed Coffey 2026 | yes | `gen_mc107.py` header reads "v.2.0" (typo, harmless) |
| `docs/index.html` | MPL-2.0 header | Ed Coffey 2026 | yes | web patcher |
| `mc107/src/sample_chop.c`, `mc107/src/button_nav.c` | **No header.** README attributes them to RowdyVoyeur. In mc101-rex the files also have no header; that repository's `LICENSE` is MPL-2.0 and its README licence notice says "Copyright 2026 Ed Coffey". | **Unclear** (RowdyVoyeur and/or Ed Coffey) | yes, verbatim | **TG-005**: get written confirmation of licence and copyright holder before modifying or redistributing outside the verbatim snapshot |
| `README.md`, `ROADMAP.md`, `sdk/README.md`, `.gitignore` | none | — | yes | covered by the README's MPL statement at best; documentation only |
| `patches/*.pat`, `docs/*.pat`, `*/firmware.ini` | none (build outputs) | — | yes | Executable/data form of MPL code whose source **is** public (this snapshot + mc101-rex `sites.json`). Redistribution is acceptable with a pointer to that source (MPL §3.2(a)); `THIRD_PARTY_NOTICES.md` provides it |
| `docs/mc101-boot.xorpatch` | none; README's MPL statement presumably covers it | Ed Coffey (presumed) | **NO** | see §5 |

Upstream has **no top-level LICENSE file**; MPL-2.0 Exhibit A allows a notice in a "LICENSE file
in a relevant directory" when per-file notices are impractical, so the README statement plus
per-file headers is the evidence relied on. Recommendation to upstream: add a LICENSE file.

## 3. Obligations we take on by vendoring (MPL-2.0)

1. Keep every upstream notice intact — enforced by `tools/upstream/snapshot.py verify` (byte-exact).
2. Any file we **modify** stays MPL-2.0 and must remain available in source form. Policy: we
   never edit inside `third_party/`; modified copies live elsewhere with the original notice plus
   a "Modified by Twisted Genetics, <date>, <summary>" line, and are listed in `THIRD_PARTY_NOTICES.md`.
3. When we distribute anything built from MPL files (e.g. `.pat`), recipients must be told where
   the corresponding source is — the release notes and `THIRD_PARTY_NOTICES.md` do this.
4. Include the MPL text — `LICENSE`.

## 4. Roland proprietary material

* **Never committed or distributed:** stock update files (`RPG69_*_up.bin`), anything extracted or
  decrypted from them (`App1_Main*`, `sdram1.bin`, `idm1.bin`, wavetables), boot ROM dumps, flash
  dumps, key tables. `.gitignore` blocks the usual names; reviewers must still check every PR.
* **Product owner supplies** their own stock firmware from https://www.roland.com/global/support/.
* **Facts about the firmware** (addresses, instruction signatures, CRC-32 of original bytes) are
  recorded as needed for patch verification. Patches contain only replacement bytes (audit A-17).
* **Distribution model:** independently authored patch files plus transformation tools that run
  locally on the user's own firmware. Complete modified Roland images are not distributed.

## 5. Why `mc101-boot.xorpatch` is not vendored

The xorpatch contains the **compiled, encrypted** mc-101-boot bootloader. Upstream states its
code is MPL-2.0, but the bootloader source is not published (audit A-01). The copyright holder may
distribute his own work as he wishes; **we** are not the copyright holder, so if we redistributed
the binary we would be distributing MPL "Executable Form" and would have to make the Source Code
Form available or say how to obtain it (MPL-2.0 §3.2(a)) — which we cannot do. Until the source is
available we reference the upstream file by URL and SHA-256 only
(`0465c4de…a4de`, 52,236 bytes, in `third_party/edco-mc-107.lock.json`), and users obtain it from
upstream's own patcher.

## 6. Reverse engineering and decryption ⚖

Upstream's build depends on `App1_Main` decrypted with a key derived from a boot-ROM dump. That
step circumvents an encryption measure applied by Roland. Whether doing so for interoperability on
one's own device is lawful depends on jurisdiction — for example, the UK Copyright, Designs and
Patents Act 1988 contains both decompilation-for-interoperability provisions (s.50B) and
anti-circumvention provisions for computer programs (s.296); the US DMCA §1201 has an
interoperability exception (§1201(f)). **This project will not perform or automate decryption,
will not store or distribute keys, ROM dumps or decrypted images, and will not proceed with the
disassembly route in the SD root cause report §7 without the product owner's explicit decision.**

## 7. Dependencies

| Dependency | Use | Licence | Distributed? |
|---|---|---|---|
| Python standard library | all host tools | PSF | no (user installs Python) |
| GitHub Actions `actions/checkout`, `actions/setup-python`, `actions/upload-artifact` | CI | MIT | no |
| clang/LLVM (CI image) | compile check only | Apache-2.0 with LLVM exception | no |
| Upstream build only: `arm-none-eabi-gcc`/binutils (GPL-3.0), `capstone` (BSD-3-Clause) | not used by our code; needed only by `tools/build/rebuild_upstream.py` | — | no |

No third-party code is vendored apart from the MC-107 snapshot.

## 8. Open items

| ID | Item | Owner |
|---|---|---|
| TG-001 | Request mc-101-boot source from Ed Coffey | Product owner |
| TG-005 | Confirm licence + copyright for `sample_chop.c` / `button_nav.c` with RowdyVoyeur and Ed Coffey | Product owner |
| TG-016 | Decide on the decryption/disassembly route (§6) | Product owner |
| — | Confirm MPL-2.0 as this repository's licence (§1) | Product owner |
