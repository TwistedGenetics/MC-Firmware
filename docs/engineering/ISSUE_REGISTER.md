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
| TG-001 | mc-101-boot source: provenance and correspondence with the distributed binary | MC-101 | High | P1 | Independent review required | Independent review required |
| TG-002 | Upstream ROADMAP sizes/record counts stale | MC-101 | Low | P3 | Confirmed defect | Independent review required |
| TG-003 | Upstream `.pat` build not reproducible; toolchain unpinned | MC-101 | Medium | P2 | Confirmed defect | Independent review required |
| TG-004 | Upstream compiles for Cortex-M7; hardware is Cortex-M4 | MC-101 | Low | P3 | Potential risk | Independent review required |
| TG-005 | Licence/copyright of sample_chop.c, button_nav.c unclear | MC-101 | Medium | P2 | Potential risk | Independent review required |
| TG-006 | Stale address comments in upstream C sources | MC-101 | Low | P3 | Confirmed defect | Independent review required |
| TG-007 | Device patch applier has no address range check | MC-101 | Medium | P2 | Confirmed defect | Independent review required |
| TG-008 | SDRAM "free" regions lack allocator/BSS evidence | MC-101 | High | P1 (before any new code) | Potential risk | Independent review required |
| TG-009 | ITCM0_HI availability contradictory | MC-101 | Medium | P3 | Not investigated | — |
| TG-010 | Ownership of 0x61800000–0x61FFFFFF unclear | MC-101 | Medium | P2 (Phase 3) | Under investigation | — |
| TG-011 | Published sample time exceeds reported SDRAM size | MC-101 | Medium | P2 (Phase 3) | Under investigation | Independent review required |
| TG-012 | SD capacity limit root cause unknown (S2 resolved at source level; S1/S3 open) | MC-101 | High | P1 | Under investigation | Independent review required |
| TG-013 | Three independent SD stacks must each be qualified (S2 now auditable) | MC-101 | High | P1 | Potential risk | Independent review required |
| TG-014 | MC-107 features not verified on product-owner hardware | MC-101 | Medium | P2 | Hardware testing required | — |
| TG-015 | Stock recovery path unverified on product-owner unit | MC-101 | High | P1 | Hardware testing required | — |
| TG-016 | Disassembly route needs decryption (legal + hardware decision) | MC-101 | Medium | P2 | Under investigation | Independent review required |
| TG-017 | Patch integrity is CRC-32 only (no authenticity) | MC-101 | Low | P3 | Potential risk | — |
| TG-018 | ITCM0_LO top relies on 2 KiB MSP assumption | MC-101 | Medium | P3 | Potential risk | Independent review required |
| TG-019 | MC-707 compatibility entirely uninvestigated | MC-707 | — | P3 (Phase 5) | Not investigated | — |
| TG-020 | CI actions pinned by tag, not SHA | — | Low | P3 | Potential risk | — |
| TG-021 | Upstream web patcher packs .pat/.ini without pinned hashes | MC-101 | Low | P3 | Potential risk | — |
| TG-022 | Foundation tooling (sdcap, mc1p_check) not yet used on real cards/hardware | MC-101 | Medium | P1 | Host-side testing passed | Independent review required |
| TG-023 | embedded-sdmmc 0.10.0 can allocate clusters past the end of the volume | MC-101 | High (for any FS write path) | P2 (before any FS write feature) | Confirmed defect | Independent review required |
| TG-024 | mc-101-boot release toolchain not pinned in source; Rust 1.98.0 reproduces payload structure | MC-101 | Medium | P2 | Host-side testing passed | Independent review required |
| TG-025 | S2 halts on a corrupt or mismatched BPB and hangs on a directory loop | MC-101 | Low | P3 | Potential risk | Independent review required |
| TG-026 | mc-101-boot USB MSC has no LBA range check | MC-101 | Low | P3 | Potential risk | Independent review required |
| TG-027 | `firmware.ini` silently drops invalid paths and extra patches | MC-101 | Medium | P2 | Confirmed defect | Independent review required |
| TG-028 | App1 (S3) C_SIZE extraction width unverified (hypothesis H5-S3) | MC-101 | High (if true: data corruption) | P1 | Under investigation | Independent review required |
| TG-029 | Upstream documentation inconsistencies in mc-101-boot (B-10, B-11, B-12) | MC-101 | Low | P3 | Confirmed defect | Independent review required |
| TG-030 | soobrosa/mc101-firmware-re has no licence: reference only | MC-101/MC-707 | Low | P3 | Potential risk | Independent review required |
| TG-031 | mc-101-boot writes a code cave inside App1's data image (`0x602D2B00`) | MC-101 | Medium | P2 (joins TG-008) | Potential risk | Independent review required |
| TG-032 | mc-101-boot SD driver robustness gaps (R1 status ignored, unchecked `u32` adds, alignment by comment, SDUC misdecode) | MC-101 | Low | P3 | Potential risk | Independent review required |

---

## TG-001 — mc-101-boot source: provenance and correspondence with the distributed binary
* **History:** Opened 2026-12-01 as "mc-101-boot source not published". **That premise was wrong.**
  The source has been public in `edco/mc-101-re` since `6b62129` (2026-11-24). Claude's search tried
  only guessed repository names; ChatGPT found the source. Correction recorded in
  `docs/audits/MC101_BOOTLOADER_SOURCE_AUDIT.md` §0 and audit A-01.
* **Description (now):** Establish that the published source is what the distributed
  `mc101-boot.xorpatch` contains, before any finding from the source is applied to the binary users run.
* **Evidence:**
  - Source pinned at commit `69bf1f0797e69bafe645642e071059c2e1dc710d` (tree `1d7c57d6…`), vendored
    without `xtask/` in `third_party/edco-mc-101-re/`, 30 files hash-locked.
  - Licence: MPL-2.0 (LICENSE byte-identical to ours; every crate declares MPL-2.0; README Exhibit A
    "Copyright 2026 Ed Coffey"). `docs/LICENSING_REVIEW.md` §5.
  - Timing: xorpatch last changed in mc-107 `78e6b7a` (2026-11-28 23:48 +1100); `69bf1f0` follows
    9 minutes later with a matching subject. Circumstantial.
  - Rebuild (CI runs 46554092778, 46554431306): `69bf1f0` with **Rust 1.98.0** gives 51,972 bytes
    (51,984 padded). Its length **and** 3DES-ECB block-equality structure (SHA-256 `da6a012d…d280`)
    match the distributed payload. Rust 1.97.0, 1.99.0, 1.100.0 and 1.100.1 differ; the parent commit
    `77bd40c` with 1.98.0 differs. Builds are deterministic per toolchain (3 runs). Audit §2, §8.1.
  - Second pair: `6b62129` with 1.98.0 reproduces the length and structure of the 24 Nov distributed
    generation (48,656 bytes, run 46556385482). Its content points to mc-107 `1dd5791`. Audit §2.1.
  - Ten xorpatch versions were distributed, but only three source commits exist: most builds have
    no published source.
  - **Calibration:** four distributed payloads (`c907b60`…`1dd5791`) share one structure while
    differing in 3–5 ciphertext blocks (constant changes). Structure matching cannot see such edits.
* **Not established:** byte identity. ECB structure cannot show that differing blocks hold the same
  plaintext, and §2.1 shows constant-only edits occur in practice between distributed builds. That needs the key (stock C0A + boot-ROM dump: TG-016 decision) or upstream confirmation.
* **Proposed correction:** (1) Independent review of the comparison method and results.
  (2) Ask Ed Coffey to confirm the commit and toolchain behind `78e6b7a`, and to add a
  `rust-toolchain.toml` (TG-024). (3) Keep the xorpatch itself un-vendored until licensing review
  of its Roland-derived container is complete.
* **Validation:** Independent review accepts §2/§8.1 **and** either upstream confirmation or a
  key-based byte comparison. Do not close before then (directive).
* **Source refs:** `docs/audits/MC101_BOOTLOADER_SOURCE_AUDIT.md` §0-§2.1, §8; `mc101/bootloader/xorpatch_ecb_fingerprint.json`,
  `mc101/bootloader/xorpatch_history.json`;
  `tools/firmware-analysis/boot_fingerprint.py`; `.github/workflows/ci.yml` jobs `bootloader-rebuild`, `bootloader-rebuild-control`.

## TG-002 — Upstream ROADMAP sizes/record counts stale
* **Evidence:** ROADMAP: mc107-0.pat 91 records/17,900 B; actual 102/18,484 B. ROADMAP: xorpatch
  47,388 B, boot 47,168 B; actual 52,236 B / 51,984 B. `tests/integration/test_upstream_baseline.py::test_upstream_roadmap_size_claims_are_stale`.
* **Proposed correction:** Report upstream. Our docs quote measured values only.
* **Validation:** n/a (documentation).

## TG-003 — Upstream `.pat` build not reproducible; toolchain unpinned
* **Scope:** the MC-107 `.pat` build in edco/mc-107. The bootloader is tracked separately (TG-024).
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

## TG-007 — Device patch applier has no address range check
* **Evidence:**
  - Reference verifier in `sdk/mkpatch.py` has no range checks (negative offsets index from the end
    of the Python buffer). Audit A-07.
  - **Device side, now confirmed from source:** `firmware_cfg.rs` L89-166 validates framing and CRCs
    only; `main.rs` L460-472 then writes, copies and fills arbitrary physical addresses; MC1P `flags`
    (L104) is never validated. Bootloader audit B-27. Class: source reading (not hardware).
* **Proposed correction:** (1) all packages produced by this project pass `mc1p_check.py` (region map,
  wraparound, roles), enforced in `package_baseline.py`; (2) upstream proposal C-4: allow-list of
  regions and reject non-zero flags.
* **Validation:** unit tests in `tests/unit/test_mc1p.py` (passing). Device-side behaviour unchanged
  until upstream adopts C-4.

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
* **Evidence:** `research/sd-card/SD_CAPACITY_ROOT_CAUSE_REPORT.md` rev. 2 (hypotheses H1–H8, matrix A–H).
  - **S2 resolved at source level:** no capacity limit up to 2 TB; 22-bit C_SIZE; block addressing;
    restrictions are MBR + FAT16/FAT32 only (audit B-01…B-04; 16 Rust tests).
  - SD controller identified at register level (TMIO/SDHI-family layout at `0x4000_5000`; no vendor claimed).
  - S3: one specific lead, C_SIZE width at App1 ITCM `0x0100_4DB0` (TG-028).
  - S1: unknown; treated as SDHC-only.
* **Proposed correction:** None yet. Run HT-010…HT-028 first; firmware changes only if formatting is
  insufficient. No S2 change for capacity (report §9).
* **Validation:** HT-022/023 pass at 64/128/256 GB (stock) and HT-031 (MC-107).

## TG-013 — Three independent SD stacks must each be qualified
* **Description:** App0 updater (S1), mc-101-boot (S2), App1_Main (S3) each read the card independently.
  `docs/architecture/MC101_STORAGE_ARCHITECTURE.md`.
* **Update 2026-12-01:** S2 is now auditable from source. That says nothing about S1 or S3 (Roland code).
  - From source, a card S2 cannot read does **not** stop the unit: it boots **stock, unpatched**, with
    no error (audit §3). A bad `.pat` or a corrupt BPB halts instead (TG-025).
  - S2 accepts only MBR with FAT16/FAT32 type IDs; exFAT (0x07) and GPT give a stock boot.
* **Risk:** a large card that works at runtime can (a) silently lose MC-107 (S2 rejects its layout) or
  (b) be unusable for recovery (S1).
* **Mitigation:** recovery card always ≤32 GB SDHC; HT-030, HT-033, HT-034 test S2 explicitly.

## TG-014 — MC-107 features not verified on product-owner hardware
* **Evidence:** upstream ROADMAP hardware status; `tests/regression/MC107_FEATURE_REGRESSION.md`.

## TG-015 — Stock recovery path unverified on product-owner unit
* **Validation:** HT-002 and HT-050 pass. Blocks every R4 test.

## TG-016 — Disassembly route needs decryption
* **Description:** SD driver and FAT code are in encrypted App1_Main; decryption depends on a boot-ROM
  dump (hardware procedure with a modified C1A) and raises legal questions (`docs/LICENSING_REVIEW.md` §6).
* **Update 2026-12-01:**
  - The route would now be targeted: start at App1 ITCM `0x0100_4DB0` (TG-028).
  - The same key would also allow a byte-exact check of TG-001.
  - The key-derivation and 3DES tooling in `edco/mc-101-re/mc-101-boot/xtask` was **not vendored**,
    pending this decision (`docs/LICENSING_REVIEW.md` §5).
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

## TG-023 — embedded-sdmmc 0.10.0 can allocate clusters past the end of the volume
* **Description:** `find_next_free_cluster` (FAT32 arm, `fat/volume.rs` L1128-1158) checks the end
  bound only once per FAT sector, so it can return a zero padding entry ≥ `cluster_count + 2`;
  `alloc_cluster` (L1164-1196) links it into the file without a check. File data then lands beyond the
  volume's data region. Happens on a full volume and also when the next-free hint is near the end.
  Fixed upstream in develop commit `03adea3` (PR #255). No release tag contains it as of 2026-12-01 (latest crate tag: `v0.10.0`).
* **Evidence:** `research/fat32/EMBEDDED_SDMMC_ANALYSIS.md` E-01; transcribed tests
  `v0_10_allocates_past_end_of_full_volume`, `v0_10_allocates_past_end_even_when_space_is_free_at_the_start`
  (both pass, i.e. the defect reproduces); the fixed transcription stays in range.
* **Reachability:** none in mc-101-boot (read-only). mc-1r1's `write_root_file` would reach it but is
  uncalled at `69bf1f0`.
* **Proposed correction:** C-1: use a release containing `03adea3` (or vendor the fix) before any
  firmware we ship writes through embedded-sdmmc. Report upstream if no release follows.
* **Validation:** transcribed test of the new version stays in range; host image test at 64 GB.

## TG-024 — mc-101-boot release toolchain not pinned; Rust 1.98.0 reproduces payload structure
* **Description:** No `rust-toolchain.toml`. Binary size changes by up to 544 bytes between Rust
  1.97.0 and 1.100.1, so the toolchain is part of the build input.
* **Evidence:** CI rebuild table, audit §8.1: 1.98.0 is the only toolchain tried whose output matches
  the distributed payload's length and ECB structure; outputs are deterministic per toolchain.
* **Proposed correction:** C-7 upstream; any build we produce pins 1.98.0 (or a later, documented
  version) and records the `.bin` SHA-256.
* **Validation:** two independent builds with the pinned toolchain give the same SHA-256.

## TG-025 — S2 halts on a corrupt or mismatched BPB and hangs on a directory loop
* **Description:** embedded-sdmmc 0.10.0 divides by `blocks_per_cluster` without a zero check and
  subtracts without an underflow check (E-02). Example: an exFAT boot sector in a partition typed
  0x0B/0x0C. The panic shows "FAULT: PANIC" (`main.rs` L910). A directory-chain loop iterates forever
  (E-06).
* **Evidence:** source reading (audit B-25; embedded-sdmmc analysis §3). Not reproduced on hardware.
* **Recovery:** remove the card; the unit then boots stock (no card) or MC-107 (good card).
* **Proposed correction:** C-2 upstream. Our formatting procedure always writes type 0x0C with a valid
  FAT32 BPB. Optional HT (expendable card, approval) to confirm the halt is recoverable.

## TG-026 — mc-101-boot USB MSC has no LBA range check
* **Description:** READ(10)/WRITE(10) pass the host's LBA to the card unchecked (`msc.rs` L561-586,
  L640-678). Out-of-range requests time out and return MEDIUM ERROR instead of ILLEGAL REQUEST
  (0x05/0x21). The `u32` LBA advance cannot wrap for any card below C_SIZE 0x3FFFC0 (TST).
* **Proposed correction:** C-3 upstream. No action needed for capacity.

## TG-027 — `firmware.ini` silently drops invalid paths and extra patches
* **Description:** Paths over 96 bytes, containing `..` or a backslash are dropped; patches beyond
  four per core are dropped; unknown keys and sections are ignored. Nothing is shown on the LCD.
* **Evidence:** `firmware_cfg.rs` L13, L263-277, L307-313 (audit B-28).
* **Mitigation in place:** `tools/firmware-analysis/tgfw/inifile.py` models the bootloader grammar and
  reports every drop (`tests/integration/test_upstream_baseline.py`).
* **Proposed correction:** C-5 upstream (reject, with an LCD message). Our packager refuses an ini with
  any reported problem.

## TG-028 — App1 (S3) C_SIZE extraction width unverified (hypothesis H5-S3)
* **Description:** Upstream RE places App1's CSD capacity decode at ITCM `0x0100_4DB0` (App1 file offset
  `0x31754C`) and annotates the SDHC path as the 22-bit C_SIZE field, without publishing the instruction
  sequence. If App1 actually kept 16 bits, a 64 GB card would appear as ≈29.64 GB and addresses beyond
  the apparent size would wrap: data corruption on a full-size FAT32 volume.
* **Evidence:** UPS only (`mc-1r1/USB_STORAGE_HW.md` B.3); signature table TST
  `hypothesis_16bit_c_size_signatures`; `research/sd-card/SD_DRIVER_ANALYSIS.md` §6-§7.
* **Prior:** Low–Medium. No positive evidence; not excluded.
* **Validation:** HT-020 records the capacity the device displays (compare with the signature table);
  HT-022 verifies filler data after every device write; or disassembly (TG-016).
* **Why P1:** it decides whether HT-022 on a full-size card is safe to continue after the first write.

## TG-029 — Upstream documentation inconsistencies in mc-101-boot
* B-10: `0x4000_5000` named both `REMAP_BASE` and `SDHI_BASE` (`memmap.rs` L75, L204); older traces place
  SDHI at `0x4006F000` (Core 1 view).
* B-11: `FS_DMA_BUF` described as an SDRAM buffer but linked into SRAM0 (`sd.rs` L128-133, `link.x` L47-54).
* B-12: ROADMAP quotes a 47,388-byte xorpatch; shipped file is 52,236 bytes (cf. TG-002).
* **Correction:** report upstream (R-B3). Our documents use the SDHI interpretation and measured sizes.

## TG-030 — soobrosa/mc101-firmware-re has no licence
* **Evidence:** repository @ `800241673bc0db59b4f67ba9579f3ecf38029b63` has no LICENSE/COPYING file
  and no licence statement in README; default copyright applies. Its `LEGAL.md` quotes Roland EULA §3(a)
  (no reverse engineering) and discusses EU/German law (not legal advice).
* **Relevance to SD work:** none found (no SD/SDHC/SDXC/SDHI terms; no hits for `0x4000_5000`, `0x01004DB0`).
* **Decision:** reference only; **nothing imported**. Cite by commit if ever used. Licence enquiry only
  if a concrete need arises.

## TG-031 — mc-101-boot writes a code cave inside App1's data image
* **Description:** `c1a_stub.rs` L20-28 uses `0x602D_2B00` (`CAVE02_BASE`) inside the App1_Main image,
  in the initialised-data range of the mc101-rex map, plus SDRAM staging areas
  `0x6160_0000–0x616F_FFFF`, `0x6180_0000`, `0x61A0_0000–0x61EF_FFFF`.
* **Evidence:** source (audit B-29). Works on upstream hardware (upstream claim).
* **Risk:** same evidence gap as TG-008 (no proof the range is unused padding).
* **Validation:** as TG-008.

## TG-032 — mc-101-boot SD driver robustness gaps
* B-21 R1 card-status bits ignored on data commands; B-22 unchecked `u32` additions in PIO multi-block
  paths (not reachable today); B-23 32-byte DMA alignment required by comment only; B-24 CSD_STRUCTURE
  2/3 (SDUC) decoded through the v1 path (pinned by a test).
* **Correction:** C-6 upstream; only relevant if we ship our own bootloader build. No capacity impact
  up to 2 TB.
