# MC-107 Upstream Engineering Audit

| | |
|---|---|
| **Audited repository** | https://github.com/edco/mc-107 |
| **Pinned commit** | `7dbdc11c28d535cdaf7a873857be19dea8a0e925` (2026-11-30 23:28:55 +1100, Edward Coffey, "Implemented better MC-707 driver compatibility, updated some name strings") |
| **Related repository** | https://github.com/RowdyVoyeur/mc101-rex @ `721b088012b3f8fd85e2e421915ab6b9753f0909` (2026-11-22) — reference only |
| **Audit date** | 2026-12-01 |
| **Auditor** | Claude Code (implementation role). **Not independently reviewed** — see `docs/engineering/CHATGPT_HANDOVER.md`. |
| **Hardware involvement** | None. Every conclusion below is from static review, host-side parsing, host-side compilation or host-side disassembly. |
| **Revision** | Rev. 2 (2026-12-01): **A-01 corrected**: the mc-101-boot source *is* public (edco/mc-101-re). See `docs/audits/MC101_BOOTLOADER_SOURCE_AUDIT.md`. Rev. 1 text is kept below, struck through where wrong. |

## 1. Scope and method

The upstream repository at the pinned commit contains 22 files (696 KiB): documentation, a C/Rust
patch SDK (`sdk/`), two C sources and two Python build scripts (`mc107/`), two prebuilt runtime
patch containers (`patches/*.pat`, duplicated under `docs/`), a static web patcher
(`docs/index.html`) and an encrypted bootloader delta (`docs/mc101-boot.xorpatch`).

Methods used, each recorded so it can be repeated:

| Method | Tool | Reproduce with |
|---|---|---|
| Source and documentation review | manual | read `third_party/edco-mc-107/` |
| Licence-header inventory | `grep -rn "Copyright\|License"` | §4 of this report |
| MC1P container parsing and region validation | `tools/firmware-analysis/mc1p_check.py` (independent re-implementation) | `python tools/firmware-analysis/mc1p_check.py --target mc101/targets/mc101-v1.82.json --core c0 third_party/edco-mc-107/patches/mc107-0.pat` |
| MC1X xorpatch header parsing | `tools/firmware-analysis/xorpatch_info.py` | run against the upstream `docs/mc101-boot.xorpatch` |
| Disassembly of WRITE_RAW code blobs | LLVM 18 `llvm-objdump --triple=thumbv7em-none-eabi --mcpu=cortex-m4` | §6.3 |
| Host compile of C sources | clang 18 (gate) and runner-default clang (watch) `--target=thumbv7em-none-eabi -mcpu=cortex-m4 -Wall -Wextra` | CI job `upstream-c-compile-check` |

Things that could **not** be done, and why:

* **Rebuild the `.pat` files from source.** Requires `App1_Main_decrypted.bin` and `sdram1.bin`
  (Roland firmware, decrypted), the RowdyVoyeur `sites.json`, `arm-none-eabi-gcc` and Python
  `capstone`. None were available. `tools/build/rebuild_upstream.py` is prepared for the product
  owner (finding A-04).
* **Audit the bootloader** *(rev. 1 statement; corrected in rev. 2)*. ~~`mc-101-boot` source is not
  in the repository and was not found as a public repository (finding A-01).~~ It is not in this
  repository, but it **is** public in `edco/mc-101-re` (found by ChatGPT; my search only tried
  guessed repository names). It is now audited separately: `docs/audits/MC101_BOOTLOADER_SOURCE_AUDIT.md`.
* **Check runtime patch application against the stock image.** WRITE records carry only a CRC-32
  of the expected original bytes; verifying them needs the stock decrypted image.

## 2. Classification key

| Class | Meaning |
|---|---|
| **Confirmed defect** | Demonstrated by evidence in this report. |
| **Potential risk** | A plausible failure mode with supporting evidence, not demonstrated. |
| **Verified functionality** | Independently confirmed by the method stated (host-side unless said otherwise). |
| **Unverified claim** | Stated by upstream; not independently confirmed by this project. |
| **Research requirement** | An open question that blocks or shapes later work. |

## 3. Architecture as documented upstream (summary, all *upstream-claimed*)

```
Power-on
  └─ Boot ROM (0x01200000, 16 KiB mask ROM)
       └─ App0 (SPI flash sector 0, "BMC 0.10", plaintext)       ← never modified by MC-107
            ├─ [SHIFT] held → SD-card update loader (= UPDATE =)  ← stock recovery path
            └─ normal → App1_Main container (flash 0x000C0000, 3DES-encrypted)
                 MC-107 install replaces this container with:
                 stock ciphertext + modified 8-byte hook block @0x78 + appended encrypted mc-101-boot
                   └─ mc-101-boot (Rust; source in edco/mc-101-re, see rev. 2 note on A-01)
                        ├─ [MULTI FX] held → USB Mass Storage of the SD card (own SD + USB stack)
                        ├─ reads /firmware/firmware.ini, streams .pat files from SD
                        ├─ applies mc107-0.pat to App1_Main in SDRAM (Core 0)
                        ├─ stages mc107-1.pat at 0x61600000; c1a_stub intercepts Core 1 image load
                        └─ jumps to stock App1_Main → Core 0 RTOS + Core 1 Zen-Core engine
```

Core responsibilities (mc101-rex `docs/system_architecture_and_boot_flow.md`): both cores are
ARM Cortex-M4 r0p1 (CPUID `0x410FC241`). **Core 0** runs μT-Kernel/TOPPERS and owns UI, display,
sequencer, **SD card storage**, USB and high-level MIDI. **Core 1** runs the bare-metal Zen-Core
synthesis/DSP engine and audio DMA. They share a 32 MiB SDRAM window (`0x60000000–0x61FFFFFF`)
and communicate via an IPC mailbox at `0x01140000`.

The **MC1P v2** format (16-byte header; WRITE / COPY / FILL / WRITE_RAW records) is documented
in upstream `ROADMAP.md` and re-implemented independently in `tools/firmware-analysis/tgfw/mc1p.py`.
The **MC1X v2** xorpatch layout is undocumented; it was derived from its consumer
(`docs/index.html`) and is recorded in `tools/firmware-analysis/tgfw/mc1x.py`.

The memory map used for validation is `mc101/targets/mc101-v1.82.json`; every region carries its
source and an evidence status.

## 4. Licensing observations (detail in `docs/LICENSING_REVIEW.md`)

| File(s) | Header | Copyright line |
|---|---|---|
| `sdk/mkpatch.py`, `sdk/ld/*.ld`, `mc107/build.py`, `mc107/gen_mc107.py`, `docs/index.html` | MPL-2.0 Exhibit A notice | "Copyright 2026 Ed Coffey" |
| `mc107/src/sample_chop.c`, `mc107/src/button_nav.c` | **none** | **none** |
| `README.md`, `ROADMAP.md`, `sdk/README.md`, `.gitignore`, `patches/*`, `docs/*.pat`, `docs/firmware.ini`, `docs/mc101-boot.xorpatch` | none | none |
| Repository root | **no LICENSE file** | README: "Ed Coffey's original code in this repository is licensed under MPL-2.0" |

RowdyVoyeur/mc101-rex (origin of `sample_chop.c` / `button_nav.c` per the MC-107 README
attribution) has a top-level MPL-2.0 `LICENSE` file, but its README licence section reads
"Copyright 2026 Ed Coffey", and the two C files carry no notice in either repository.

## 5. Findings

### Confirmed defects

**A-03 — Upstream documentation does not match shipped binaries.** (Low; doc)
`ROADMAP.md` states `mc107-0.pat` has 91 records / 17,900 bytes; the shipped file has **102
records / 18,484 bytes** (CRC valid). It states `mc101-boot.xorpatch` is 47,388 bytes and
`mc101-boot.bin` 47,168 bytes; the shipped xorpatch is **52,236 bytes** with `boot_len` **51,984**.
The patched `RPG69_C0A_up.bin` is quoted as 3,546,768 bytes; the xorpatch header implies
**3,551,584** bytes. `mc107-1.pat` (49 records / 712 bytes) matches. Evidence: `tests/integration/test_upstream_baseline.py`,
`xorpatch_info.py`. Impact: host-verification results in ROADMAP describe an earlier build; they
cannot be relied on for the current binaries.

**A-04 — Upstream build is not reproducible from the repository.** (Medium; reproducibility)
`mc107/build.py` resolves inputs relative to a parent workspace: `vendor/mc101_sys_v182/extracts/...`
(Roland images), and `external/mc101-rex-8track/8-track/manifest/sites.json` (an unpinned
checkout of another repository). `gen_mc107.py` writes to `<workspace>/mc-107/mc107/build/` and
requires `capstone`. None of these dependencies are declared or pinned. Evidence: source lines in
`build.py` `main()` and `gen_mc107.py` header constants.

**A-05 — Toolchain is unpinned.** (Medium; reproducibility)
`arm-none-eabi-gcc/as/ld/objcopy/nm` and `capstone` are invoked without version requirements. The
WRITE_RAW payloads (≈18 KiB of compiled code/tables in `mc107-0.pat`) are compiler output, so the
shipped `.pat` hashes cannot be expected to reproduce on a different toolchain. Evidence: `gen_mc107.py`
subprocess calls; no lock file anywhere in the repository.

**A-14 — Source comments describe superseded memory placement.** (Low; doc)
`sample_chop.c` and `button_nav.c` headers still describe "zero-padded SDRAM caves" at
`0x602D4A00–0x602DAE7F`; the README and SDK state all modules now live in `SDRAM0_FREE`
(`0x60F8_0000+`), which the shipped `.pat` confirms (all WRITE_RAW/FILL records are in
`0x60F80000–0x60FC3228`). Risk: a future maintainer trusting the comments.

### Potential risks

**A-01 — ~~Bootloader source is not published.~~ Bootloader source lives in a separate repository; correspondence with the shipped binary unproven.** (rev. 2: Medium; provenance)

> **Correction (rev. 2, 2026-12-01).** The rev. 1 finding below is **wrong in its premise.** The
> source has been public at https://github.com/edco/mc-101-re (subtree `mc-101-boot/`) since commit
> `6b62129` (2026-11-24). The search behind rev. 1 tried only guessed names (`edco/mc-101-boot` and
> variants) and never listed the author's repositories. Current state:
> - Source pinned at `69bf1f0`, MPL-2.0, vendored in `third_party/edco-mc-101-re/`.
> - Consequence (1) below no longer holds: stack S2 is audited (bootloader audit §4).
> - Consequence (2): the applier has **no** address range check (bootloader audit B-27, TG-007);
>   it verifies all CRCs before applying (B-05); a failure halts (§3).
> - Consequence (3) is reduced: Source Code Form exists. A Rust 1.98.0 rebuild of `69bf1f0` matches
>   the shipped payload's length and ECB block structure, but byte identity is unproven, so the
>   xorpatch is still not vendored (`docs/LICENSING_REVIEW.md` §5.2).
> - Remaining action: upstream confirmation of the exact commit and toolchain (TG-001, TG-024).
>
> Rev. 1 text, kept for the record:

`mc-101-boot` (SD driver `sd.rs`, FAT reader, `firmware_cfg.rs`, USB MSC `msc.rs`, `c1a_stub.rs`)
is referenced throughout ROADMAP but absent from the repository; `github.com/edco/mc-101-boot`
and close variants were not publicly reachable on 2026-12-01. It ships only as an encrypted
payload inside `docs/mc101-boot.xorpatch`. Consequences: (1) the code that reads the SD card on
every MC-107 boot — and therefore one of the three SD stacks relevant to capacity (see the root
cause report) — cannot be reviewed; (2) the MC1P applier's actual bounds checking, atomicity and
failure behaviour are unknown; (3) redistributing the xorpatch would make us a distributor of
Executable Form without Source Code Form (MPL-2.0 §3.2). **This project does not vendor the
xorpatch.** Action: ask the upstream author for the source (ISSUE TG-001).

**A-02 — Licence and authorship of `sample_chop.c` / `button_nav.c` are ambiguous.** (Medium; licensing)
No header in either repository; MC-107 README credits RowdyVoyeur; mc101-rex's README licence
notice names Ed Coffey; mc101-rex's `LICENSE` is MPL-2.0. The most reasonable reading is that the
files are MPL-2.0 via the repository-level licence file, but the copyright holder is unclear.
Action: written confirmation from both parties before modifying or redistributing these files
outside the vendored snapshot (TG-005).

**A-06 — Code is compiled for Cortex-M7; hardware is Cortex-M4.** (Low)
`gen_mc107.py` passes `-mcpu=cortex-m7` to gcc and gas. Both are ARMv7E-M, and no float ABI flags
are given (soft-float default), so the instruction sets should coincide. Host evidence: all 14
WRITE_RAW blobs in the shipped `mc107-0.pat` were disassembled for Cortex-M4 and contain **no VFP
instructions** (counts of `v*.f32`/`v*.f64` = 0; undecodable halfwords appear in three blobs —
`0x60F88000` (1), `0x60FC0400` (23), `0x60FC2400` (113) — consistent with literal pools and data
tables, not yet individually confirmed). Risk remains for future code (e.g. any `double` would be emitted as FPv5-D16
instructions that fault on an M4). Twisted Genetics builds must target `-mcpu=cortex-m4`.

**A-07 — Reference MC1P verifier has no address bounds or region checks.** (Medium; safety)
`sdk/mkpatch.py::verify_and_apply_mc1p_v2` (stated to mirror the firmware) computes
`m_off = addr - base_addr` and slices a Python `bytearray` without range checks. A record below
`base_addr` produces a negative offset, which Python silently interprets from the *end* of the
buffer; a record above it is silently truncated. On the device, the equivalent applier writes
physical memory. ~~Whether `firmware_cfg.rs` range-checks is unknown (A-01).~~ *Rev. 2:* it does
not; framing and CRCs only (bootloader audit B-27). Positive: the
reference does verify **all** WRITE CRCs before applying **any** record (two-pass). Mitigation in
this project: `mc1p_check.py` rejects any record outside the target memory map, any unverified
write outside a `patch_free` region, and wraparound.

**A-08 — Patch integrity is CRC-32 only; no authenticity.** (Low–Medium; security)
Any `.pat` on the SD card with a valid CRC is executed with full privileges on both cores. CRC-32
detects accidental corruption, not tampering. Threat requires physical/SD access, so the risk is
low for a personal instrument, but it must be stated in user documentation (`SECURITY.md`).

**A-09 — "Free" SDRAM regions are inferred from image extents, not from an allocator map.** (High; data/audio integrity)
`SDRAM0_FREE` (`0x60F80000–0x60FFFFFF`) is chosen as space above App1_Main's image whose use by
BSS/heap/UI buffers/Wave RAM (`0x603565B0–0x60F7FFFF`, ~12 MiB) is documented only in outline.
On Core 1, MC-107 relocates the DSP output program to `0x61389FE0` (fill from `0x61389B20`) —
**outside** the SDK's documented `SDRAM1_FREE` (`0x61392000+`), immediately after the end of
`sdram1.bin`'s loaded image (`0x61389AFC`). Neither choice is supported by a published map of
stock BSS/heap extents. Hardware boots and 8-track audio works on the upstream author's unit,
which is evidence against *immediate* conflict but not proof that no stock code path (e.g. a
rarely used feature, a large project, a full sample memory) ever touches these addresses. Silent
corruption here would present as audio glitches or corrupted project data — exactly the failures
this project must not introduce. Action: TG-008 (memory-map evidence) before any new code is
placed in either region.

**A-11 — `ITCM0_LO` upper bound assumes a 2 KiB main stack.** (Medium)
`ITCM0_LO` ends at `0x01050000`; the Core 0 initial MSP is `0x01050800`. The region is therefore
safe only if MSP-based execution (reset path, exception/interrupt nesting under the RTOS) never
uses more than 2 KiB. No evidence is given. MC-107 does not currently place code there (verified:
no `.pat` record targets `0x0104xxxx`). Policy: do not use ITCM0_LO until the stack high-water
mark is measured.

**A-16 — Web patcher does not hash-check the `.pat`/`.ini` files it zips.** (Low)
`docs/index.html` verifies the stock input SHA-256 and the patched `RPG69_C0A_up.bin` output
SHA-256 (good), but fetches `firmware.ini`, `mc107-0.pat`, `mc107-1.pat` from the same origin and
zips them without comparing to pinned hashes. Integrity then rests on GitHub Pages and on the
bootloader's CRC check. Our future patcher (`tools/patcher/`) must pin every packaged file.

### Verified functionality (host-side only)

**A-18 — MC1P containers are well formed.** Both shipped `.pat` files parse completely, header
CRC-32 matches, version 2, flags 0, no trailing bytes, record counts consistent.

**A-19 — Every record lands in a documented region with the right role.** Against
`mc101/targets/mc101-v1.82.json`: `mc107-0.pat` → 85 verified WRITEs inside `APP1_MAIN_IMAGE`
(764 bytes), 14 WRITE_RAW + 3 FILL inside `SDRAM0_FREE` (18,076 bytes); **0 errors, 0 warnings**.
`mc107-1.pat` → 31 WRITEs inside `SDRAM1_IMAGE` (128 bytes); 7 COPY, 10 WRITE_RAW, 1 FILL inside
`MC107_C1_DSP_RELOC` (32,860 bytes); COPY sources inside `SDRAM1_IMAGE`; **0 errors, 10 warnings**,
all of the form "WRITE_RAW inside an earlier COPY" — the intended 5 × (32-byte template copy + 2
slot-ID patches) of `build.py` step 3, which relies on in-order application.

**A-20 — C sources compile cleanly for Cortex-M4 with clang 18.** `sample_chop.c` and `button_nav.c`
compile with clang 18 (`thumbv7em`, `-mcpu=cortex-m4 -Os -ffreestanding -fno-builtin -Wall -Wextra`)
with zero warnings. (Different compiler from upstream; a static-quality signal, not a reproduction.)
Newer clang reports eight diagnostics — see A-24.

**A-13 — `sdram1.bin` end-address discrepancy explained.** mc101-rex quotes `0x61389B1C`;
`build.py` maps `sdram1.bin[0x20:]` to `0x61000000`, giving a loaded end of `0x61389AFC`. The
0x20-byte container header accounts for the difference. The target file uses `0x61389AFC`.

**A-17 — "Zero Roland bytes" claim: accurate in substance, approximate in letter.** `.pat` WRITE
records carry *replacement* bytes only; originals are represented by CRC-32. Some replacements are
small edits of stock instruction encodings (e.g. `0x6101EDA6`: `cmp r1,#5` → `cmp r1,#9`, five of
six bytes unchanged). The xorpatch carries XOR deltas of the container header and hook block
plus an encrypted payload. Nothing resembling a redistributable portion of Roland code was found.

**A-24 — clang 21 `-Wunterminated-string-initialization` diagnostics are intentional fixed-width
buffers.** First CI run (ubuntu runner, clang 21.1.8) reported 8 diagnostics in `sample_chop.c`:
six in `fmt_zoom()` (`static const char zlbl[ZOOM_LEVELS][3] = {"1x ", …, "32x"}`) and two 16-byte
LCD messages (`char ok[16] = "OK S01->P01 W1  "` at line 867, `"DONE! 00 PADS OK"` at line 903).
The arrays deliberately omit the NUL terminator. Inspection of every consumer: `fmt_zoom()` copies
exactly 3 bytes; `set_msg()` copies exactly 16 bytes into `g_chop.msg`; `lcd_write_row()` writes
exactly 16 columns. No consumer treats them as NUL-terminated strings, so there is no over-read
(host-side code inspection, not tested on hardware). In C this initialisation is legal (C++ would
reject it). Treatment: not silenced; CI gates on pinned clang-18 and runs the runner's default
clang with warnings visible. Any Twisted Genetics copy of this code should declare such buffers
with `__attribute__((nonstring))` so the intent is explicit.

### Unverified claims (upstream statements this project has not confirmed)

**A-15 / A-22 — Hardware status.** Upstream ROADMAP marks as hardware-verified (on the author's
unit): web patcher + bootloader flash, `[MULTI FX]` USB MSC, Core 0 + Core 1 patch boot, 8-track +
downmix USB audio, extended Drum Pad Edit. Pending: `SMPL CHOP`, Button Nav, `WMT1–4` per-layer
WAV/Sample Edit, `RecSource`/`ScatterPos` routing. None of this has been tested on the product
owner's hardware. All appear in `tests/regression/MC107_FEATURE_REGRESSION.md` as "hardware testing
required".

**A-10 — `ITCM0_HI` (`0x01050800–0x0107FFFF`) availability.** Upstream lists it as a *potential*
gain pending verification; mc101-rex lists the same range as "ITCM scratch / stack / dynamic
allocations" with the Boot ROM MSP at `0x01060000`. Conflicting; treated as **reserved**.

### Research requirements

**A-12 — Upper SDRAM ownership.** `sdk/ld/stock_c0.ld` defines `fw_cur_track_byte = 0x61800200`;
mc101-rex describes `0x61800000–0x61FC5890` as user-sample Wave RAM; mc-101-boot uses
`0x61A00000` as a temporary buffer before App1_Main starts. Ownership of this range matters for
sample-memory work (Phase 3) and must be mapped (TG-010).

**A-21 — Two USB mass-storage implementations.** Stock firmware exposes the SD card over USB when
`[PROJECT]` is held at power-on (mc101-rex; Roland documentation); mc-101-boot adds its own MSC on
`[MULTI FX]` with SDRAM ping-pong buffers. Each has its own SD access path and both must be
included in capacity testing.

**A-23 — MC-707.** The pinned commit's "better MC-707 driver compatibility" refers to MC-107
presenting the MC-707's USB vendor PID (`0x0229`) so the MC-707 driver can be used with an MC-101.
There is no MC-707 firmware support in upstream. Nothing here transfers to the MC-707 without
separate analysis (Phase 5).

## 6. Supporting evidence

### 6.1 Pinned file hashes
Recorded in `third_party/edco-mc-107.lock.json` and checked in CI. Key artefacts:

| File | SHA-256 | Size |
|---|---|---|
| `patches/mc107-0.pat` | `473dee19b8feb3bebbf84bcb992fd425e1a93dea5f3bb9ac1f80d3f8410a1cb8` | 18,484 |
| `patches/mc107-1.pat` | `5297b3b2cf97082875b5b97fdb66949d002e1676ba4a4a48c579ec3093a20e95` | 712 |
| `docs/mc101-boot.xorpatch` (not vendored) | `0465c4decd2e01e04782eff96bbb7b7b553becd7fe6458ad05f01f563734a4de` | 52,236 |

### 6.2 MC1X header of the pinned xorpatch
`version 2`, `stock_payload_len 3,499,440`, `hook_offset 0x78`, `boot_len 51,984`;
expected stock `RPG69_C0A_up.bin` SHA-256 `ebdb8d987232a31972c881065254419187d586d73bb1c808e681b5dd278d8cf6`
(3,499,600 bytes); expected patched output SHA-256
`aecbabfa926321d48d0421b74d78acdb970c598e1e0139e5f1128a7ed7592565` (3,551,584 bytes).

### 6.3 Disassembly check (A-06)
```
for each WRITE_RAW record of mc107-0.pat:
  llvm-objcopy -I binary -O elf32-littlearm --rename-section .data=.text,code blob.bin blob.o
  llvm-objdump -d --triple=thumbv7em-none-eabi --mcpu=cortex-m4 blob.o
  count lines matching  \sv[a-z]+(\.f32|\.f64)   -> 0 in all 14 blobs
```

## 7. Recommendations (ordered)

1. ~~Obtain `mc-101-boot` source (A-01).~~ *Rev. 2:* source found and audited; confirm the
   commit/toolchain behind the shipped binary with upstream (TG-001).
2. Obtain written licence/authorship confirmation for `sample_chop.c` / `button_nav.c` (A-02).
3. Pin a toolchain and reproduce the upstream `.pat` hashes on the product owner's machine (A-04, A-05) using `tools/build/rebuild_upstream.py`.
4. Build a memory-ownership map with evidence before placing any new code in SDRAM (A-09, A-11, A-12).
5. Keep all MC-107 features in the hardware regression list until each is checked on the product owner's unit (A-15).
