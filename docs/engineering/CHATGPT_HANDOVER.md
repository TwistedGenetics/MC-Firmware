# Independent Engineering Handover → ChatGPT

**Milestone:** v0.0.1 engineering foundation (+ start of v0.1.0 SD research)
**Repository commit:** the commit that introduced this revision of this file
(`git log -1 --format=%H -- docs/engineering/CHATGPT_HANDOVER.md`). Branch `main`.
**Prepared by:** Claude Code, 2026-12-01. **Please verify against the repository, not this summary.**

## 1. Objectives of this milestone
Spec "Initial execution instructions" steps 1–14: repository structure, governance, licensing,
upstream pin + audit, reproducible baseline, recovery requirements, SD subsystem identification,
capacity-limit investigation, root-cause report, issue register, hardware checklist, this handover.

## 2. What was done — and what was not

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

## 3. Files (all new in this milestone)
Root governance files; `docs/**`; `research/**`; `mc101/targets/mc101-v1.82.json`;
`tools/firmware-analysis/**`, `tools/sd-card-testing/**`, `tools/build/**`, `tools/upstream/**`;
`tests/**`; `.github/workflows/ci.yml`; `third_party/edco-mc-107/**` (verbatim upstream).

## 4. Algorithms implemented (please review the code, not this list)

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

## 5. Firmware addresses and their evidence
No new addresses were introduced. All addresses are upstream/mc101-rex claims, collected in
`mc101/targets/mc101-v1.82.json` with per-region `status` and `evidence`. Two values were derived by
this project and need checking:
* `SDRAM1_IMAGE` end `0x61389AFC` = `0x61000000 + (3,709,724 − 0x20)` (audit A-13).
* `MC107_C1_DSP_RELOC` `0x61389B20–0x61392000`, inferred from `mc107-1.pat` records (FILL at
  `0x61389B20`, COPY to `0x61389FE0`) and the SDK comment; marked `hardware-observed` only.

## 6. Build and test results (this environment: Linux, Python 3.13, clang/LLVM 18)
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

## 7. Hardware test results
**None.** No device has been touched.

## 8. Outstanding questions (for the product owner unless noted)
1. TG-001 — Will Ed Coffey publish mc-101-boot source?
2. TG-005 — Licence/copyright confirmation for `sample_chop.c` / `button_nav.c`.
3. TG-016 — Is the decryption/disassembly route acceptable (legal + hardware), if testing shows a firmware limit?
4. Confirm MPL-2.0 as this repository's licence.
5. (ChatGPT) Is the hypothesis ranking in the root-cause report §5 sound? Is any discriminating test missing?

## 9. Known limitations
* SD controller, driver and FAT implementation are unanalysed (encrypted image).
* Memory regions' "free" status is upstream-claimed or hardware-observed only (TG-008).
* `sdcap` raw-device paths are untested on real cards (host tests pass on macOS/Windows/Linux).
* `rebuild_upstream.py` has never executed.
* CI actions pinned by tag, not SHA (TG-020).

## 10. Identified risks (top)
TG-008 (silent memory corruption from "free" regions) · TG-013 (three SD stacks; MC-107 boot or
recovery can fail on cards the runtime accepts) · TG-015 (recovery path unverified) · TG-001
(bootloader unauditable).

## 11. Requested independent review — specific checks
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

## 12. How to reproduce everything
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

## 13. References
See `research/sd-card/SD_CAPACITY_ROOT_CAUSE_REPORT.md` §9 and `docs/audits/…` §1.

## 14. Review outcome (to be filled by ChatGPT / product owner)
| Item | Reviewer | Date | Outcome | Notes |
|---|---|---|---|---|
| | | | | |
