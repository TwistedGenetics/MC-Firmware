# Changelog

All notable changes. Format: Keep a Changelog. Versions are provisional (see ROADMAP).

## [Unreleased] — v0.0.2 bootloader source discovery (ChatGPT directive)

### Added
- Vendored `edco/mc-101-re` @ `69bf1f0` (`LICENSE`, `README.md`, `mc-101-boot/` minus `xtask/`), hash-locked; `snapshot.py` verifies every lock in `third_party/`.
- `docs/audits/MC101_BOOTLOADER_SOURCE_AUDIT.md`, `docs/architecture/MC101_STORAGE_ARCHITECTURE.md`,
  `research/sd-card/SD_DRIVER_ANALYSIS.md`, `research/fat32/EMBEDDED_SDMMC_ANALYSIS.md`.
- `tests/rust/bootloader_capacity.rs`: 16 host tests of the CSD decode, addressing, saturation, READ CAPACITY,
  DMA and MSC arithmetic (decimal GB and binary GiB, 4 GB–2 TB), the H5-S3 signature table, and embedded-sdmmc 0.10.0's
  past-end-of-volume allocation (with the upstream fix as control).
- Key-free ECB fingerprint tool (`tools/firmware-analysis/boot_fingerprint.py`, `tgfw/ecbfp.py`) with `--history`, the pinned
  fingerprint of the distributed bootloader payload (`mc101/bootloader/xorpatch_ecb_fingerprint.json`) and fingerprints of
  all 10 historical xorpatch versions (`xorpatch_history.json`).
- CI: Rust capacity tests; upstream shared-crate host tests; non-gating bootloader rebuilds with Rust 1.97.0–1.100.1
  plus negative controls (parent commits).
- Issues TG-023…TG-032; hardware tests HT-033, HT-034; research probe RP-01 (not scheduled).

### Changed
- `firmware.ini` model (`tgfw/inifile.py`) now follows the bootloader's grammar and reports every silent drop.
- Root-cause report rev. 2; issue register, handover, hardware checklist, licensing review, recovery §4.2,
  system overview, roadmap, UPSTREAM, THIRD_PARTY_NOTICES updated.
- CI control build for `6b62129` installs `binutils-arm-none-eabi` (that commit links with `arm-none-eabi-ld`); with Rust 1.98.0 it
  matches the 24 Nov distributed generation.
- `boot_fingerprint.py xorpatch` rejects MC1X versions other than 2 and over-long `boot_len` (it previously read the v1 file with v2 offsets).

### Corrected
- Rev. 1 documents said the mc-101-boot source was not public. It has been public in `edco/mc-101-re` since
  2026-11-24 (A-01, TG-001, root-cause report, licensing review, UPSTREAM, bootloader README).
- An earlier wording of the S3 lead attributed upstream's halfword loads to the SDHC C_SIZE path; they are on the SDSC path.

### Not done
- No firmware changes. No hardware tests. No bootloader installed or released. No independent review yet.

## [Unreleased] — v0.0.1 engineering foundation

### Added
- Repository structure, governance (`ENGINEERING_CHARTER.md`, `CLAUDE.md`, `CONTRIBUTING.md`, `SECURITY.md`).
- Hash-locked upstream snapshot `third_party/edco-mc-107/` @ `7dbdc11` (bootloader xorpatch excluded) and `tools/upstream/snapshot.py`.
- Upstream engineering audit, licensing review, recovery requirements, SD capacity root-cause report,
  issue register, hardware test checklist, ChatGPT handover.
- `mc101/targets/mc101-v1.82.json` memory map with per-region evidence status.
- `tools/firmware-analysis`: MC1P v2 validator (region roles, bounds, overlaps, copy-source hazards), MC1X header reader, firmware.ini parser.
- `tools/sd-card-testing/sdcap.py`: partition/FAT32/exFAT inspection, file extent location vs 32 GiB boundary, FAT usage scan, FAT32 geometry tables, stamped fill/verify with aliasing diagnosis, test WAVs, tree snapshots, sparse FAT32 test images.
- `tools/build/package_baseline.py` (deterministic SD package of pinned patches) and `rebuild_upstream.py` (not yet executed).
- 51 stdlib-only host tests; GitHub Actions CI (Linux/macOS/Windows; clang Cortex-M4 compile check of upstream C).

### Changed
- CI C compile check now gates on pinned clang-18 (`-Werror`) and runs the runner's default clang non-fatally; first CI run's clang 21 diagnostics analysed as audit A-24.

### Not done
- No firmware changes. No hardware tests. No independent review yet.
