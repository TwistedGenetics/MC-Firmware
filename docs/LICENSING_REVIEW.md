# Licensing Review

| | |
|---|---|
| **Date** | 2026-12-01 |
| **Prepared by** | Claude Code — this is an engineering record, **not legal advice**. Points marked ⚖ need the product owner's decision, and where money, distribution or legal exposure is involved, a qualified adviser's. |
| **Upstream reviewed** | edco/mc-107 @ `7dbdc11`; RowdyVoyeur/mc101-rex @ `721b088`; **rev. 2:** edco/mc-101-re @ `69bf1f0`; soobrosa/mc101-firmware-re @ `8002416`; embedded-sdmmc-rs `v0.10.0` (`10edd5a`) |
| **Revision** | Rev. 2, 2026-12-01: §5 rewritten (bootloader source is public), §5.1–§5.4 added. Rev. 1 said the mc-101-boot source was not published; **that was wrong** (audit `MC101_BOOTLOADER_SOURCE_AUDIT.md` §0). |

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

## 5. The mc-101-boot bootloader

### 5.1 Source: edco/mc-101-re (vendored, minus `xtask/`)

| Item | Evidence | Verdict |
|---|---|---|
| Repository licence | `LICENSE` = MPL-2.0 text, SHA-256 `fab3dd6b…3e85`, byte-identical to ours | MPL-2.0 |
| Crate licences | every `Cargo.toml` in `mc-101-boot/` declares `license = "MPL-2.0"` | MPL-2.0 |
| Copyright | README Exhibit A: "Copyright 2026 Ed Coffey"; no per-file notices in `.rs` files | Ed Coffey |
| Per-file notices | absent; MPL-2.0 Exhibit A permits the notice in a LICENSE/README "in a relevant directory" | acceptable |
| Roland material in the source | none found: register addresses, App1 addresses and stock-instruction descriptions are facts about the firmware; the two hand-assembled Thumb stubs (`c1a_stub.rs` L231-255) decode to a generic word-copy loop and a two-instruction return (disassembly), not to Roland code | none |

**Vendored:** `LICENSE`, `README.md` and `mc-101-boot/` at `69bf1f0`, byte-exact, 30 files locked in
`third_party/edco-mc-101-re.lock.json`. Obligations as §3.

**Not vendored: `mc-101-boot/xtask/`** (4 files, hashes recorded in the lock's `excluded` map). It is
the host packager. It builds the C0A container, 3DES-encrypts it, and (`des3.rs`) derives Roland's
key from a user-supplied boot-ROM dump. That is tooling for the circumvention step in §6, and it is
not needed to audit or rebuild the bootloader. It stays out until the product owner decides TG-016.
Its 3 host tests were run from the upstream clone only.

**`mc-1r1/`** (same repository) is a reference only; not vendored.

**CI build artefacts.** The non-gating `bootloader-rebuild` jobs upload the rebuilt
`mc101-boot.bin` as a short-lived workflow artefact. That is MPL Executable Form of Ed Coffey's
code; the corresponding source is in the same repository (`third_party/edco-mc-101-re/`), which
satisfies MPL §3.2(a). It contains no Roland code. It is **not** a release and must not be
installed on hardware (directive §7).

### 5.2 Why `mc101-boot.xorpatch` is still not vendored

The xorpatch is the **compiled, 3DES-encrypted** bootloader plus an XOR delta against Roland's
encrypted C0A container. Rev. 1 kept it out because the source was not public. The source is now
public, but two questions remain:
1. **Correspondence.** If we redistributed it under MPL we would have to point to its Source Code
   Form. `69bf1f0` is very probably that source, but it is not byte-proven (TG-001).
2. **Roland-derived content.** The payload is encrypted with Roland's key and the delta is computed
   against Roland's container. Whether that makes the file partly Roland-derived needs a decision.

The `reason` text for this file in `third_party/edco-mc-107.lock.json` still carries the rev. 1
wording ("Source Code Form is not published"). This section supersedes it; the lock is regenerated
only at the next reviewed re-sync. The MC1X layout was cross-checked against the producer
(`xtask/src/main.rs` L212-244; upstream comments it as "zero vendor bytes"); the 64-byte footer's
derivation was not examined.

Until both are settled we keep referencing upstream's file by URL and SHA-256 only
(`0465c4de…a4de`, 52,236 bytes, in `third_party/edco-mc-107.lock.json`). Users obtain it from
upstream's own patcher. Its key-free ECB fingerprint (`mc101/bootloader/xorpatch_ecb_fingerprint.json`)
records only lengths, counts and a hash of the block-equality pattern: no ciphertext, no plaintext.

### 5.3 soobrosa/mc101-firmware-re: no licence, reference only

- Commit `800241673bc0db59b4f67ba9579f3ecf38029b63` (2026-08-17). No `LICENSE`/`COPYING` file and no
  licence statement in the README, so default copyright applies: **nothing may be imported.**
- Its `LEGAL.md` (a German researcher's notes, explicitly "not legal advice") quotes Roland's EULA
  §3(a) as prohibiting modification, reverse engineering, decompiling and disassembly of the
  software. That is relevant to §6 and to TG-016. We have **not** verified the EULA text ourselves;
  the product owner should read the EULA that came with their own firmware download.
- No SD-related content was found (no SDHC/SDXC/SDHI terms; no hits for `0x4000_5000` or
  `0x01004DB0`). Tracked as TG-030.

### 5.4 embedded-sdmmc snippets in a test

`tests/rust/bootloader_capacity.rs` transcribes a few expressions from embedded-sdmmc-rs `v0.10.0`
(`fat/volume.rs`: free-cluster search, allocation search, `cluster_to_block`) and the fixed search
from commit `03adea3`, to test them on a host. The crate is dual-licensed MIT OR Apache-2.0; we use
it under **MIT**. The file header names the source, the copyright holders and the licence; the full
MIT text is in `THIRD_PARTY_NOTICES.md`. The rest of that file is MPL-2.0 (Twisted Genetics) and
also transcribes short expressions from mc-101-boot (MPL-2.0, Ed Coffey), attributed in the header.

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
| Upstream build only: `arm-none-eabi-gcc`/binutils (GPL-3.0), `capstone` (BSD-3-Clause) | not used by our code; needed only by `tools/build/rebuild_upstream.py` (and binutils by the `6b62129` control build in CI) | — | no |
| Rust toolchains 1.97.0–1.100.1 (rustup, CI) | rebuild of mc-101-boot; host tests | MIT OR Apache-2.0 | no |
| Crates in `mc-101-boot/Cargo.lock` (100 packages, e.g. embedded-sdmmc 0.10.0, embassy-*) | fetched by Cargo in CI to rebuild mc-101-boot | various permissive (per crate) | only inside the short-lived CI artefact (§5.1) |
| embedded-sdmmc-rs `v0.10.0` | short expressions transcribed into one test file (§5.4) | MIT (elected from MIT OR Apache-2.0) | as source, with notice |

Vendored third-party code: the MC-107 snapshot and the mc-101-boot source (§5.1).

## 8. Open items

| ID | Item | Owner |
|---|---|---|
| TG-001 | Ask Ed Coffey to confirm the commit and toolchain behind the distributed bootloader (`78e6b7a`) | Product owner |
| §5.2 | Decide whether the xorpatch may be vendored once TG-001 is settled | Product owner |
| TG-030 | soobrosa repository: reference only unless a licence is granted | — |
| TG-005 | Confirm licence + copyright for `sample_chop.c` / `button_nav.c` with RowdyVoyeur and Ed Coffey | Product owner |
| TG-016 | Decide on the decryption/disassembly route (§6) | Product owner |
| — | Confirm MPL-2.0 as this repository's licence (§1) | Product owner |
