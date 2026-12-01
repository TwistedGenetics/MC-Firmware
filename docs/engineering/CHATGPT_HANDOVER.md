# Independent Engineering Handover → ChatGPT

**Current milestone:** v0.0.2, response to the "Independent Engineering Directive: Bootloader Source Discovery"
**Repository commit:** the commit that introduced this revision of this file
(`git log -1 --format=%H -- docs/engineering/CHATGPT_HANDOVER.md`). Branch `research/mc101-boot-source`,
fast-forwarded to `main`.
**Prepared by:** Claude Code, 2026-12-01. **Please verify against the repository, not this summary.**
The previous milestone's handover (v0.0.1) is kept unchanged at the end of this file, with notes where it is superseded.

---

## A. Milestone v0.0.2: bootloader source discovery

### A1. What the directive asked, and where each item is

| Directive item | State | Where |
|---|---|---|
| Resolve and record the commit | done. `69bf1f07…` is the **commit** SHA (the directive called it a tree SHA); its tree is `1d7c57d6…` | bootloader audit header |
| Reopen findings that assumed the source was unavailable | done: TG-001, A-01, TG-013, root-cause report (rev. 2), this handover, licensing review (rev. 2), architecture docs, roadmap, UPSTREAM, recovery §4.2, bootloader README | see A3 |
| Do not close TG-001 before licensing, provenance and binary correspondence are investigated | all three investigated; TG-001 is **Independent review required**, **not closed** | ISSUE_REGISTER TG-001 |
| Audit sd.rs, fs.rs, dmac.rs, msc.rs, usb.rs, main.rs, memmap.rs, firmware_cfg.rs, Cargo.toml/lock, ROADMAP, LICENSE, mc-1r1 SD | done (coverage in A6) | `docs/audits/MC101_BOOTLOADER_SOURCE_AUDIT.md` |
| SDXC details; identify the controller without a vendor claim | TMIO/SDHI-family layout; no vendor claimed | `research/sd-card/SD_DRIVER_ANALYSIS.md` |
| Audit embedded-sdmmc at the locked version | 0.10.0 audited; one confirmed defect (E-01), six robustness issues | `research/fat32/EMBEDDED_SDMMC_ANALYSIS.md` |
| Capacity arithmetic + regression tests (decimal GB and binary GiB) | 16 Rust host tests | `tests/rust/bootloader_capacity.rs` |
| Reproducible bootloader build | done in CI; Rust 1.98.0 matches length + ECB structure | bootloader audit §8 |
| Preserve S1/S2/S3; reassess the need for firmware modification | done | `docs/architecture/MC101_STORAGE_ARCHITECTURE.md`; root-cause report §9 |
| soobrosa/mc101-firmware-re: verify licence before importing | no licence → reference only, nothing imported | licensing review §5.3; TG-030 |
| Commit to TwistedGenetics/MC-Firmware | done | this commit |

### A2. Key findings (each with its evidence class)

1. **The source is the probable origin of the shipped bootloader.** [CI build + key-free ciphertext comparison]
   - `69bf1f0` + Rust 1.98.0 + `Cargo.lock` → 51,972 bytes (51,984 padded).
   - Length and 3DES-ECB block-equality structure match the distributed payload (structure SHA-256 `da6a012d…d280`).
   - Four other toolchains and the parent commit differ, so the comparison discriminates.
   - The earlier commit `6b62129`, same toolchain, reproduces the 24 Nov distributed generation:
     two independent source/binary pairs match with Rust 1.98.0.
   - Builds are deterministic per toolchain (same SHA-256 in three CI runs).
   - **Not byte identity.** Real-data calibration: four distributed builds that differ only in
     constants share one structure (A5).
2. **S2 has no capacity limit up to 2 TB.** [source + host tests]
   - 22-bit C_SIZE, `u64` capacity, block addressing for SDHC/SDXC, READ CAPACITY(16) for USB MSC.
   - The only saturation is at exactly 2 TiB (theoretical).
3. **S2's real restriction is the file-system layer.** [source]
   - embedded-sdmmc 0.10.0: MBR only; type IDs 0x04/0x06/0x0B/0x0C/0x0E; FAT16/FAT32; no exFAT; no GPT.
   - An unusable card, file system or `firmware.ini` gives a **silent stock boot**; a bad `.pat` halts; a corrupt BPB panics (halt); a directory loop hangs.
4. **The SD controller is a TMIO/SDHI-family register layout at `0x4000_5000`.** [source + Linux header comparison]
   - 13 of 13 offsets used are 2× the Linux `tmio_mmc` offsets; bit meanings match.
   - No vendor claimed. The version register `0x4000_51C4` is unread (RP-01, needs approval).
5. **S3 lead.** [upstream claim]
   - Upstream places App1's CSD decode at ITCM `0x0100_4DB0` and annotates it as 22-bit, without the instruction sequence.
   - A 16-bit variant (H5-S3) would show a distinctive capacity on screen (64 GB → ≈29.64 GB). HT-020 now records it.
   - Prior Low–Medium; it is a P1 item (TG-028) only because the consequence would be corruption.
6. **The firmware modification reassessment** (root-cause report §9) concludes:
   - no change to S2 for capacity;
   - formatting procedure as the baseline;
   - S3 changes only if hardware shows an S3 limit;
   - no exFAT now.

### A3. Corrections to earlier work (please check that none were missed)

| ID | Earlier statement | Correction |
|---|---|---|
| C-A01 | "mc-101-boot source not published" (A-01, TG-001, root-cause report §3, licensing §5, UPSTREAM, bootloader README, handover v0.0.1 §8 Q1, §9, §10) | Public in `edco/mc-101-re` since `6b62129` (2026-11-24). Cause: the search only tried guessed repository names. Lesson added to `CLAUDE.md` |
| C-CTRL | "SD host controller not identified" (root-cause report §4.1, SYSTEM_OVERVIEW, handover v0.0.1 step 8) | TMIO/SDHI-family layout at `0x4000_5000` (no vendor) |
| C-TG007 | "Device applier bounds checking unknown" | Confirmed: no address range check (`main.rs` L460-472) |
| C-RCV | Recovery §4.2: "removing firmware.ini: unknown"; "bad .pat: unknown" | From source: stock boot; halt (audit §3). Hardware: HT-034 |
| C-S3 | My first S3 write-up attributed upstream's `ldrh` loads to the SDHC path | They are on the SDSC path; upstream annotates the SDHC path as 22-bit. H5-S3 prior **not** raised |
| C-TST | Two of my own test assertions were wrong on first run (MSC wrap threshold; out-of-volume cluster start) | Fixed against the arithmetic; audit §7 |
| C-HT030 | HT-030 said "boots stock or hangs ⇒ cannot read the card" | Source says stock boot (silent) for unreadable cards; halt/hang are defects (TG-025) |
| C-HIST | My audit draft said mc-107 shipped "5 builds" | 10 xorpatch versions in 5 sizes (audit §2.1) |
| C-TOOL | `boot_fingerprint.py xorpatch` read any MC1X file with v2 offsets (it produced a meaningless result for the v1 file `4c607c2`) | Now rejects versions ≠ 2 and over-long `boot_len`; tests added |

### A4. Defects and risks recorded (new or changed)

| ID | Summary | Status |
|---|---|---|
| TG-001 | Source↔binary correspondence | Independent review required |
| TG-007 | Device applier has no address range check (B-27) | Confirmed defect |
| TG-023 | embedded-sdmmc 0.10.0 allocates past end of volume (E-01; fixed upstream `03adea3`, unreleased) | Confirmed defect (no impact on read-only S2) |
| TG-024 | Toolchain unpinned; 1.98.0 reproduces payload structure | Host-side testing passed |
| TG-025 | Halt on corrupt BPB (divide by zero), hang on directory loop | Potential risk |
| TG-026 | MSC has no LBA range check | Potential risk |
| TG-027 | `firmware.ini` silently drops input (mitigated in our parser) | Confirmed defect |
| TG-028 | App1 C_SIZE width unverified (H5-S3) | Under investigation |
| TG-029 | Upstream doc inconsistencies (B-10/B-11/B-12) | Confirmed defect |
| TG-030 | soobrosa repo has no licence | Potential risk (nothing imported) |
| TG-031 | Code cave at `0x602D2B00` inside App1 data image | Potential risk (joins TG-008) |
| TG-032 | SD driver robustness gaps (B-21…B-24) | Potential risk |

### A5. Reproducible build evidence

Details, all SHA-256s and the method: bootloader audit §8. Summary (GitHub `ubuntu-24.04`, `cargo build --release --locked --target thumbv7em-none-eabihf -p mc101-boot`, `llvm-objcopy -O binary`):

| Source | rustc | `.bin` | Padded | Result vs pinned payload (51,984; `da6a012d…d280`) |
|---|---|---|---|---|
| `69bf1f0` | 1.97.0 (LLVM 22.1.6) | 52,196 | 52,208 | DIFFERENT |
| `69bf1f0` | **1.98.0 (LLVM 22.1.8)** | **51,972** | **51,984** | **CONSISTENT** (6,498 blocks / 6,247 unique / 77 groups) |
| `69bf1f0` | 1.99.0 (LLVM 23.1.1) | 51,916 | 51,920 | DIFFERENT |
| `69bf1f0` | 1.100.0 (LLVM 23.1.5) | 51,908 | 51,920 | DIFFERENT |
| `69bf1f0` | 1.100.1 (LLVM 23.1.5) | 51,652 | 51,664 | DIFFERENT |
| `77bd40c` | 1.98.0 | 51,244 | 51,248 | DIFFERENT (negative control, expected) |
| `6b62129` | 1.98.0 | 48,644 | 48,656 | DIFFERENT from current; **matches the 24 Nov generation** (`c907b60`, `9cb1f71`, `0b08c62`, `1dd5791`) |

CI runs: 46554092778, 46554431306, 46556385482 (branch `research/mc101-boot-source`). The first
`6b62129` attempt failed for lack of `arm-none-eabi-ld`; the job now installs binutils.

All ten distributed xorpatch versions are fingerprinted in `mc101/bootloader/xorpatch_history.json`;
`boot_fingerprint.py compare --history` reports every match. Mapping (audit §2.1): `78e6b7a` ↔
`69bf1f0`; 24 Nov generation ↔ `6b62129` (content points to `1dd5791`); `ceff0d2`, `15fe5af`,
`b0f8c24`/`70e18a1` have no published source; `77bd40c` matches no distributed build.
1.98.0 `.bin` SHA-256: `10c89097ac8f71eb9cd4dd10c7907b462d7fa0f3bb7bcabdb97d91fae947dc39`.

**Limits of the method.**
- 3DES-ECB maps equal 8-byte plaintext blocks to equal ciphertext blocks, so the equality pattern
  survives encryption.
- A match therefore shows the rebuilt binary has the same length and the same set of positions of
  repeated blocks.
- It cannot show that non-repeated blocks are equal. A rebuild differing only inside unique blocks
  (for example a changed constant) would still be CONSISTENT.
- This is not hypothetical: the four 24 Nov payloads have identical structure but differ in 3–5
  ciphertext blocks, matching commit messages that change a staging address and a button constant.
- Byte identity needs the key (TG-016) or upstream confirmation.

### A6. Coverage

| Item | How examined |
|---|---|
| `sd.rs`, `fs.rs`, `dmac.rs`, `msc.rs`, `main.rs`, `memmap.rs`, `firmware_cfg.rs`, `link.x`, `Cargo.toml`, `ROADMAP.md`, `LICENSE` | Source reading for storage, boot flow, patching and licensing; capacity paths transcribed into tests |
| `c1a_stub.rs` | Memory use (B-29) and the two hand-assembled Thumb stubs (disassembled: generic copy loop and return; audit §8.2) |
| `usb.rs` | Reviewed for storage-relevant aspects only (DMA buffer placement, MSC hand-off). USB enumeration and IRQ logic were **not** audited in depth: no capacity arithmetic there |
| `Cargo.lock` | 100 packages with checksums; embedded-sdmmc 0.10.0 audited in full for the paths used (mount, BPB, FAT walk, directory iteration, file read) plus the write allocator |
| `mc-1r1/` | `sd.rs` byte-identical; `fs.rs`, `msc.rs` diffed; `USB_STORAGE_HW.md` read for S3 leads |
| `xtask/` | Read for the packaging/encryption method (ECB, padding, offsets); **not vendored**; its 3 host tests run from the upstream clone |
| soobrosa/mc101-firmware-re | Licence check; text search for SD content (none) |

Not covered: hardware behaviour of anything; Roland code (S1, S3); `display.rs`, `panel.rs`,
`clocks.rs`, `power.rs`, `time.rs` beyond what the boot flow calls (`power.rs` was searched for flash
writes: none).

### A7. Test output (actual)

Local sandbox (Linux, Python 3.13, rustc 1.97.0):
```
$ python3 -m unittest discover -s tests -t .
Ran 61 tests in 1.057s
OK

$ python3 tools/upstream/snapshot.py verify
snapshot OK: edco-mc-101-re: 30 files match https://github.com/edco/mc-101-re@69bf1f0797e6
snapshot OK: edco-mc-107: 21 files match https://github.com/edco/mc-107@7dbdc11c28d5

$ rustc --edition 2021 --test tests/rust/bootloader_capacity.rs -o /tmp/bootcap && /tmp/bootcap
test result: ok. 16 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out
```
(The 16 test names are listed in the bootloader audit §7.)

CI (runs 46554431306 and 46556385482): host tests on ubuntu/macOS/Windows × Python 3.11/3.13 pass; `rust-capacity-tests`
16 passed (rustc 1.100.0); `upstream-bootloader-host-tests` (upstream `shared` crate, rustc 1.100.0):
`verify_and_apply_mc1p_roundtrip ... ok`, `parse_firmware_ini_both_cores ... ok`, 2 passed; clang-18
compile gate passes.

### A8. Specific review requests

1. **ECB comparison:** is "same padded length + same block-equality structure + discriminating negative
   controls + a second matching generation" enough to move TG-001 to *Independent review required*,
   given the calibration that constant-only edits are invisible? Check `tgfw/ecbfp.py`
   (canonical labelling, padding) and `xorpatch_boot_payload` (offset `0xBC`, length at `0xB8`,
   as in `tgfw/mc1x.py`). Compare with upstream `xtask/src/main.rs` @ `69bf1f0`: L65-67 pad to
   16 bytes with zeros, L177 `encrypt_ecb` of the whole padded binary.
2. **CSD model:** check `csd_v2`/`csd_v1`/`sdhi_words` in `tests/rust/bootloader_capacity.rs` against the
   SD Physical Layer spec (C_SIZE [69:48] v2; [73:62], C_SIZE_MULT [49:47], READ_BL_LEN [83:80] v1) and
   the "response holds CSD[127:8]" convention.
3. **E-01:** confirm the transcription of `find_next_free_cluster`/`alloc_cluster` (embedded-sdmmc
   `v0.10.0`, `fat/volume.rs` L1089-1196) and that the past-end case is real.
4. **TMIO correspondence:** recheck SD_DRIVER_ANALYSIS §1 against a Linux `tmio_mmc.h` of your choice.
5. **H5-S3:** is our reading of `mc-1r1/USB_STORAGE_HW.md` B.3 fair? Is Low–Medium the right prior?
6. **Boot behaviour table** (audit §3): recheck line references in `main.rs`; especially that a
   missing/oversized `firmware.ini` really falls through to a stock boot.
7. **Checklist safety:** the new HT-020 stop rule, HT-033, HT-034. Can any of them endanger the
   recovery path or user data?
8. **Licensing:** the `xtask/` exclusion, keeping the xorpatch un-vendored (§5.2), the MIT election
   for the transcribed embedded-sdmmc expressions, and the CI artefact reasoning (§5.1).

### A9. Questions for the product owner (hardware and decisions)

1. Which SDXC cards are available for HT-010/HT-020 (capacity, brand, model)? 64 GB first.
2. Has HT-002 (stock recovery proven on this unit) been scheduled? Every R4 test depends on it.
3. Approval for the MC-107 baseline (HT-030…HT-034) naming upstream `7dbdc11` and the hashes in the checklist header.
4. TG-016: decision on the decryption/disassembly route. It would now target one function for H5-S3
   (`0x0100_4DB0`) and would also allow a byte-exact TG-001 check.
5. Will you contact Ed Coffey to confirm the commit and toolchain behind the shipped bootloader (TG-001, TG-024)?
6. Is the SD controller version-register probe (RP-01) wanted? It needs a purpose-built R4 build.

### A10. Hardware test results
**None.** No device has been touched in this milestone.

---

## B. Previous milestone: v0.0.1 engineering foundation (unchanged; superseded where noted)

Superseded by section A: step 8 "controller unidentified"; §8 Q1 (source publication); §9 first bullet
(S2 is now analysed); §10 "TG-001 (bootloader unauditable)".

### 1. Objectives of this milestone
Spec "Initial execution instructions" steps 1–14: repository structure, governance, licensing,
upstream pin + audit, reproducible baseline, recovery requirements, SD subsystem identification,
capacity-limit investigation, root-cause report, issue register, hardware checklist, this handover.

### 2. What was done — and what was not

| Step | State | Evidence |
|---|---|---|
| 1–2 Structure, governance | done | tree; `ENGINEERING_CHARTER.md`, `CLAUDE.md`, `CONTRIBUTING.md`, `SECURITY.md` |
| 3 Licensing | analysis done; 3 owner actions open | `docs/LICENSING_REVIEW.md` |
| 4 Pin upstream | done | `third_party/edco-mc-107.lock.json` (CI-verified) |
| 5 Upstream audit | static/host-side only | `docs/audits/MC107_UPSTREAM_ENGINEERING_AUDIT.md` |
| 6 Reproducible baseline | **partial**: deterministic *packaging* of pinned `.pat` done; from-source *rebuild* not possible here | `tools/build/package_baseline.py`; `tools/build/rebuild_upstream.py` (never executed) |
| 7 Recovery requirements | written, **unverified** | `docs/recovery/STOCK_FIRMWARE_RECOVERY.md` |
| 8 SD architecture | three SD stacks identified; **controller unidentified** | root-cause report §3–4 |
| 9–11 Capacity limit / FAT32-on-SDXC / report | hypotheses + test design; **no hardware data** | `research/sd-card/SD_CAPACITY_ROOT_CAUSE_REPORT.md` |
| 12 Issue register | done (TG-001…TG-022) | `docs/engineering/ISSUE_REGISTER.md` |
| 13 Hardware checklist | done | `docs/engineering/HARDWARE_TEST_CHECKLIST.md` |

### 3. Files (all new in this milestone)
Root governance files; `docs/**`; `research/**`; `mc101/targets/mc101-v1.82.json`;
`tools/firmware-analysis/**`, `tools/sd-card-testing/**`, `tools/build/**`, `tools/upstream/**`;
`tests/**`; `.github/workflows/ci.yml`; `third_party/edco-mc-107/**` (verbatim upstream).

### 4. Algorithms implemented (please review the code, not this list)

1. **MC1P v2 validator** (`tools/firmware-analysis/tgfw/mc1p.py`): full bounds-checked parse;
   header checks (magic, version 2, flags 0, CRC-32 of `data[16:]`, trailing bytes); per-record
   role policy against a region map — WRITE ⇒ `stock_image`; WRITE_RAW/FILL/COPY-dst ⇒ `patch_free`;
   COPY-src ⇒ any region of that core; nothing may touch `reserved`/`mmio`; 32-bit wraparound;
   overlap detection by sweep (adjacent-only comparison missed enclosed ranges — fixed and tested);
   COPY-source-modified-by-other-record hazard; no-op WRITE detection.
2. **FAT32 analysis** (`tools/sd-card-testing/tgsd/fat32.py`): BPB parse; FAT type by cluster count
   (fatgen103 thresholds 4085/65525); FAT sizing per fatgen103 FAT32 formula; chain walk with range,
   loop, BAD, free/reserved-value and length-cap detection; LFN assembly with checksum validation;
   extents coalescing; FAT scan; FSInfo/backup-boot checks; volume vs partition vs device bounds.
3. **Stamped test data** (`tgsd/pattern.py`): 4 KiB blocks with 32-byte self-identifying stamp +
   seeded payload (blake2b-derived seed → `random.Random.randbytes`, deterministic); classification
   payload_corrupt / aliased / stale / erased / garbage / short.
4. **Locate** (`sdcap.py locate`): path lookup → cluster chain → absolute LBA extents → bytes beyond
   the 32 GiB boundary (LBA 67,108,864).
5. **Deterministic packaging** (`tools/build/package_baseline.py`): sorted STORE zip, fixed 1980
   timestamps; validates each `.pat` first; manifest with hashes and source commit.

### 5. Firmware addresses and their evidence
No new addresses were introduced. All addresses are upstream/mc101-rex claims, collected in
`mc101/targets/mc101-v1.82.json` with per-region `status` and `evidence`. Two values were derived by
this project and need checking:
* `SDRAM1_IMAGE` end `0x61389AFC` = `0x61000000 + (3,709,724 − 0x20)` (audit A-13).
* `MC107_C1_DSP_RELOC` `0x61389B20–0x61392000`, inferred from `mc107-1.pat` records (FILL at
  `0x61389B20`, COPY to `0x61389FE0`) and the SDK comment; marked `hardware-observed` only.

### 6. Build and test results (this environment: Linux, Python 3.13, clang/LLVM 18)
* `python -m unittest discover -s tests -t .` → **51 tests, all pass** (includes sparse 40 GB,
  64 GB and 2 TB synthetic FAT32 images).
* `tools/upstream/snapshot.py verify` → 21 files match lock.
* `mc1p_check.py` → `mc107-0.pat`: 0 errors, 0 warnings; `mc107-1.pat`: 0 errors, 10 OVERLAP warnings
  (intentional template copy + slot-ID writes).
* `package_baseline.py` twice → byte-identical zip
  (`sha256 48de2d31aeb3c6b1b633dd9ff0af6d6dac7616b235d7278bc440c50a2c0e6030` on Python 3.13; hash may
  differ across Python versions — CI compares two runs within one job instead of pinning it).
* clang Cortex-M4 compile of upstream C: 0 warnings with `-Wall -Wextra`.
* Disassembly scan of 14 WRITE_RAW blobs: 0 VFP instructions.
* **GitHub CI, first run (commit `a2d6551`, run 46551242626):** host tests passed on ubuntu, macOS
  and Windows × Python 3.11 and 3.13 (on Windows the sparse-image tests skip by design). The C
  compile check failed: the runner's clang 21.1.8 reports 8 `-Wunterminated-string-initialization`
  diagnostics in upstream `sample_chop.c`, analysed as intentional fixed-width LCD buffers (audit
  A-24). CI now gates on pinned clang-18 with `-Werror` and runs default clang non-fatally so new
  diagnostics stay visible. Results of the follow-up run: see the CI history for the commit that
  introduced this paragraph.
* Raw-device code paths of `sdcap` remain untested on real cards on every OS (TG-022).
* **Not run:** upstream from-source rebuild (no stock image, no arm-none-eabi-gcc/capstone here).

### 7. Hardware test results
**None.** No device has been touched.

### 8. Outstanding questions (for the product owner unless noted)
1. TG-001 — Will Ed Coffey publish mc-101-boot source?
2. TG-005 — Licence/copyright confirmation for `sample_chop.c` / `button_nav.c`.
3. TG-016 — Is the decryption/disassembly route acceptable (legal + hardware), if testing shows a firmware limit?
4. Confirm MPL-2.0 as this repository's licence.
5. (ChatGPT) Is the hypothesis ranking in the root-cause report §5 sound? Is any discriminating test missing?

### 9. Known limitations
* SD controller, driver and FAT implementation are unanalysed (encrypted image).
* Memory regions' "free" status is upstream-claimed or hardware-observed only (TG-008).
* `sdcap` raw-device paths are untested on real cards (host tests pass on macOS/Windows/Linux).
* `rebuild_upstream.py` has never executed.
* CI actions pinned by tag, not SHA (TG-020).

### 10. Identified risks (top)
TG-008 (silent memory corruption from "free" regions) · TG-013 (three SD stacks; MC-107 boot or
recovery can fail on cards the runtime accepts) · TG-015 (recovery path unverified) · TG-001
(bootloader unauditable).

### 11. Requested independent review — specific checks
1. **Audit claims:** re-derive A-03 (sizes/records), A-07 (reference verifier bounds), A-09/A-13
   (region arithmetic), A-17 (zero-vendor-bytes reading) directly from `third_party/edco-mc-107/`.
2. **Validator correctness:** read `tgfw/mc1p.py` — are the role rules right? Any record kind or
   edge case (zero-length COPY, FILL across region edge, src==dst) mishandled?
3. **FAT32 code:** check BPB offsets, fatgen103 formula, cluster-count thresholds, LFN checksum,
   `first_cluster_at_or_after`, and that `extents()` truncation to file size is correct.
4. **Pattern classification:** can a real wraparound be misclassified as *stale* or *garbage*?
8. **A-24:** confirm every consumer of the non-terminated arrays in `sample_chop.c` reads a fixed length.
5. **Test design:** does the matrix (A–H, control) actually separate H1–H8? Is "layout B"
   (30 GiB partition on an SDXC card) a valid discriminator for card-level rejection?
6. **Safety:** anything in the hardware checklist that could endanger the recovery path or data?
7. **Licensing:** the decision not to vendor the xorpatch (MPL §3.2 reasoning).

### 12. How to reproduce everything
```sh
git clone https://github.com/TwistedGenetics/MC-Firmware && cd MC-Firmware
python -m unittest discover -s tests -t . -v
python tools/upstream/snapshot.py verify
python tools/firmware-analysis/mc1p_check.py --target mc101/targets/mc101-v1.82.json --core c1 --show-info third_party/edco-mc-107/patches/mc107-1.pat
python tools/sd-card-testing/sdcap.py geometry
python tools/sd-card-testing/sdcap.py mkimage /tmp/t.img --size 64GB && python tools/sd-card-testing/sdcap.py inspect /tmp/t.img
# upstream comparison:
git clone https://github.com/edco/mc-107 /tmp/mc-107 && git -C /tmp/mc-107 checkout 7dbdc11c28d535cdaf7a873857be19dea8a0e925
```

### 13. References
See `research/sd-card/SD_CAPACITY_ROOT_CAUSE_REPORT.md` §9 and `docs/audits/…` §1.

### 14. Review outcome (to be filled by ChatGPT / product owner)
| Item | Reviewer | Date | Outcome | Notes |
|---|---|---|---|---|
| | | | | |
