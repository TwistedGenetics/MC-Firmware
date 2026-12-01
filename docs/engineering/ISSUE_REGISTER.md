# Engineering Issue Register

Statuses (spec §23): Not investigated · Under investigation · Confirmed defect · Potential risk ·
Implementation in progress · Host-side testing passed · Hardware testing required · Hardware testing
passed · Independent review required · Independently verified · Product-owner approved.

Rule: an issue never moves to "passed", "verified" or "approved" because a document was written.
Each transition cites evidence (commit, test output, hardware record or review).

Severity: Critical · High · Medium · Low. Priority: P1 (blocks current milestone) · P2 · P3.
"Indep. review" = status of independent (ChatGPT) review of *this entry's evidence*.

| ID | Title | HW | Sev | Pri | Status | Indep. review |
|---|---|---|---|---|---|---|
| TG-001 | mc-101-boot source not published | MC-101 | High | P1 | Under investigation | Independent review required |
| TG-002 | Upstream ROADMAP sizes/record counts stale | MC-101 | Low | P3 | Confirmed defect | Independent review required |
| TG-003 | Upstream build not reproducible; toolchain unpinned | MC-101 | Medium | P2 | Confirmed defect | Independent review required |
| TG-004 | Upstream compiles for Cortex-M7; hardware is Cortex-M4 | MC-101 | Low | P3 | Potential risk | Independent review required |
| TG-005 | Licence/copyright of sample_chop.c, button_nav.c unclear | MC-101 | Medium | P2 | Potential risk | Independent review required |
| TG-006 | Stale address comments in upstream C sources | MC-101 | Low | P3 | Confirmed defect | Independent review required |
| TG-007 | Patch applier bounds checking unverified | MC-101 | Medium | P2 | Potential risk | Independent review required |
| TG-008 | SDRAM "free" regions lack allocator/BSS evidence | MC-101 | High | P1 (before any new code) | Potential risk | Independent review required |
| TG-009 | ITCM0_HI availability contradictory | MC-101 | Medium | P3 | Not investigated | — |
| TG-010 | Ownership of 0x61800000–0x61FFFFFF unclear | MC-101 | Medium | P2 (Phase 3) | Under investigation | — |
| TG-011 | Published sample time exceeds reported SDRAM size | MC-101 | Medium | P2 (Phase 3) | Under investigation | Independent review required |
| TG-012 | SD capacity limit root cause unknown | MC-101 | High | P1 | Under investigation | Independent review required |
| TG-013 | Three independent SD stacks must each be qualified | MC-101 | High | P1 | Potential risk | Independent review required |
| TG-014 | MC-107 features not verified on product-owner hardware | MC-101 | Medium | P2 | Hardware testing required | — |
| TG-015 | Stock recovery path unverified on product-owner unit | MC-101 | High | P1 | Hardware testing required | — |
| TG-016 | Disassembly route needs decryption (legal + hardware decision) | MC-101 | Medium | P2 | Under investigation | — |
| TG-017 | Patch integrity is CRC-32 only (no authenticity) | MC-101 | Low | P3 | Potential risk | — |
| TG-018 | ITCM0_LO top relies on 2 KiB MSP assumption | MC-101 | Medium | P3 | Potential risk | Independent review required |
| TG-019 | MC-707 compatibility entirely uninvestigated | MC-707 | — | P3 (Phase 5) | Not investigated | — |
| TG-020 | CI actions pinned by tag, not SHA | — | Low | P3 | Potential risk | — |
| TG-021 | Upstream web patcher packs .pat/.ini without pinned hashes | MC-101 | Low | P3 | Potential risk | — |
| TG-022 | Foundation tooling (sdcap, mc1p_check) not yet used on real cards/hardware | MC-101 | Medium | P1 | Host-side testing passed | Independent review required |

---

## TG-001 — mc-101-boot source not published
* **Description:** The MC-107 bootloader (SD driver, FAT reader, `firmware.ini` parser, MC1P applier,
  Core 1 stub, USB MSC) exists only as an encrypted binary inside `docs/mc101-boot.xorpatch`.
* **Evidence:** Absent from edco/mc-107 @ `7dbdc11`; ROADMAP references `mc-101-boot/shared/src/firmware_cfg.rs`,
  `core0/src/c1a_stub.rs`, `sd.rs`, `msc.rs`, `usb.rs`; `github.com/edco/mc-101-boot` and variants not
  publicly reachable 2026-12-01. Audit A-01.
* **Technical cause:** upstream choice.
* **Proposed correction:** Product owner asks Ed Coffey for the source (or a public repository) under MPL-2.0.
  Until then: do not vendor or redistribute the xorpatch; treat stack S2 as a black box in SD testing.
* **Validation:** Source obtained, builds, and its output reproduces the pinned xorpatch hash.
* **Source refs:** `third_party/edco-mc-107/ROADMAP.md` §Phase 1; `third_party/edco-mc-107.lock.json` "excluded".

## TG-002 — Upstream ROADMAP sizes/record counts stale
* **Evidence:** ROADMAP: mc107-0.pat 91 records/17,900 B; actual 102/18,484 B. ROADMAP: xorpatch
  47,388 B, boot 47,168 B; actual 52,236 B / 51,984 B. `tests/integration/test_upstream_baseline.py::test_upstream_roadmap_size_claims_are_stale`.
* **Proposed correction:** Report upstream. Our docs quote measured values only.
* **Validation:** n/a (documentation).

## TG-003 — Upstream build not reproducible; toolchain unpinned
* **Evidence:** `build.py` `main()` paths; `gen_mc107.py` constants; no version pins. Audit A-04/A-05.
* **Proposed correction:** `tools/build/rebuild_upstream.py` reconstructs the expected workspace and
  compares hashes; product owner runs it with their own firmware; record the toolchain that
  reproduces the pinned hashes, then pin it (container image or toolchain manifest).
* **Validation:** `REPRODUCED` output for both `.pat` files on two machines.

## TG-004 — Upstream compiles for Cortex-M7; hardware is Cortex-M4
* **Evidence:** `-mcpu=cortex-m7` in `gen_mc107.py`; CPUID `0x410FC241` (mc101-rex). Host disassembly:
  0 VFP instructions in the 14 shipped WRITE_RAW blobs (audit §6.3).
* **Proposed correction:** All Twisted Genetics builds use `-mcpu=cortex-m4 -mthumb -mfloat-abi=soft`
  (until FPU use on Core 0 is investigated). Suggest the same upstream.
* **Validation:** CI compile check with Cortex-M4 (in place); disassembly scan for FPU opcodes in every new blob.

## TG-005 — Licence/copyright of sample_chop.c, button_nav.c unclear
* **Evidence:** Audit A-02, `docs/LICENSING_REVIEW.md` §2.
* **Proposed correction:** Written confirmation from RowdyVoyeur and Ed Coffey; then add headers in our
  modified copies (never inside `third_party/`).
* **Validation:** Confirmation archived in `docs/licensing/` (to be created when received).

## TG-006 — Stale address comments in upstream C sources
* **Evidence:** Audit A-14. **Correction:** fix in any modified copy; report upstream.

## TG-007 — Patch applier bounds checking unverified
* **Evidence:** Reference verifier in `sdk/mkpatch.py` has no range checks (negative offsets index from the
  end of the Python buffer). Firmware applier source unavailable (TG-001). Audit A-07.
* **Proposed correction:** (1) all packages produced by this project pass `mc1p_check.py` (region map,
  wraparound, roles) — enforced in `package_baseline.py`; (2) review `firmware_cfg.rs` once available.
* **Validation:** unit tests in `tests/unit/test_mc1p.py` (passing); firmware review pending.

## TG-008 — SDRAM "free" regions lack allocator/BSS evidence
* **Description:** `SDRAM0_FREE` and the Core 1 DSP relocation area (`0x61389B20–0x61392000`) are chosen
  from image extents. No published evidence that stock code never allocates there.
* **Evidence:** Audit A-09; `mc101/targets/mc101-v1.82.json` statuses `hardware-observed`.
* **Proposed correction:** Before placing any new code/data: (a) disassembly-based map of BSS/heap
  bounds (requires TG-016 decision), or (b) on-device canary test — fill candidate regions with a known
  pattern at boot (via a minimal patch) and check after stress sessions (large projects, full sample
  memory, all screens). (b) is itself experimental firmware (R4).
* **Validation:** Evidence recorded per `docs/reverse-engineering/EVIDENCE_STANDARD.md`; region status
  raised to `verified` only with that evidence.

## TG-009 — ITCM0_HI availability contradictory
* **Evidence:** Upstream "potential gain pending verification" vs mc101-rex "ITCM scratch/stack/dynamic
  allocations", Boot ROM MSP `0x01060000`. Region marked `reserved` in the target file.

## TG-010 — Ownership of 0x61800000–0x61FFFFFF unclear
* **Evidence:** `fw_cur_track_byte = 0x61800200` (sdk `stock_c0.ld`) inside the range mc101-rex calls user
  sample Wave RAM; mc-101-boot uses `0x61A00000` pre-boot. Audit A-12. Phase 3 prerequisite.

## TG-011 — Published sample time exceeds reported SDRAM size
* **Description:** Roland states total User Sample time of 12 min mono / 6 min stereo at 44.1 kHz. At
  16-bit PCM that is ≈63.5 MB (12 × 60 × 44,100 × 2 B), but mc101-rex reports 32 MiB of physical SDRAM
  shared by both cores (A25 unconnected, mirroring every 32 MiB).
* **Possible explanations (none verified):** samples stored in a reduced/compressed format; SDRAM larger
  than reported; Roland's figure measured differently.
* **Why it matters:** Phase 3 (sample RAM) and Phase 4 (streaming) assumptions depend on it.
* **Validation:** measurement (import samples until full; compare with file sizes), or RE evidence.
* **Source:** https://www.roland.com/global/products/mc-101/articles/ ; mc101-rex system architecture doc §2.1.

## TG-012 — SD capacity limit root cause unknown
* **Evidence:** `research/sd-card/SD_CAPACITY_ROOT_CAUSE_REPORT.md` — hypotheses H1–H8, matrix A–H.
* **Proposed correction:** None yet. Run HT-010…HT-028 first; firmware changes only if formatting is insufficient.
* **Validation:** HT-022/023 pass at 64/128/256 GB (stock) and HT-031 (MC-107).

## TG-013 — Three independent SD stacks must each be qualified
* **Description:** App0 updater (S1), mc-101-boot (S2), App1_Main (S3) each read the card independently.
* **Risk:** a large card that works at runtime can (a) stop MC-107 booting (S2) or (b) be unusable for
  recovery (S1). **Mitigation:** recovery card always ≤32 GB SDHC; HT-030 tests S2 explicitly.

## TG-014 — MC-107 features not verified on product-owner hardware
* **Evidence:** upstream ROADMAP hardware status; `tests/regression/MC107_FEATURE_REGRESSION.md`.

## TG-015 — Stock recovery path unverified on product-owner unit
* **Validation:** HT-002 and HT-050 pass. Blocks every R4 test.

## TG-016 — Disassembly route needs decryption
* **Description:** SD driver and FAT code are in encrypted App1_Main; decryption depends on a boot-ROM
  dump (hardware procedure with a modified C1A) and raises legal questions (`docs/LICENSING_REVIEW.md` §6).
* **Decision needed from:** product owner. Not required if baseline testing resolves Phase 1.

## TG-017 — Patch integrity is CRC-32 only
* Audit A-08. Documented in `SECURITY.md`. Consider signed packages only if the bootloader is ours to change.

## TG-018 — ITCM0_LO top relies on 2 KiB MSP assumption
* Audit A-11. Do not use ITCM0_LO until MSP high-water mark is measured.

## TG-019 — MC-707 compatibility uninvestigated
* Spec Phase 5. Never flash MC-101 images on MC-707. `mc707/` holds placeholders only.

## TG-020 — CI actions pinned by tag, not SHA
* Pin `actions/checkout`, `actions/setup-python`, `actions/upload-artifact` to verified commit SHAs.
* First CI run also warned that `actions/checkout@v4` and `actions/setup-python@v5` target the deprecated
  Node.js 20 runtime; move to the current major versions when SHA-pinning (verify versions at that time).

## TG-021 — Upstream web patcher packs .pat/.ini without pinned hashes
* Audit A-16. Our patcher design requires every packaged file to be hash-pinned.

## TG-022 — Foundation tooling not yet used on real cards/hardware
* **Evidence:** 51 host tests pass (`python -m unittest discover -s tests -t .`), including sparse 64 GB,
  40 GB and 2 TB synthetic FAT32 images; GitHub CI run 46551242626 passed them on ubuntu, macOS and
  Windows (Python 3.11, 3.13; sparse-image tests skipped on Windows). Raw-device access on real cards untested.
* **Validation:** HT-010 on at least one card per OS used by the product owner.
