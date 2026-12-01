# Changelog

All notable changes. Format: Keep a Changelog. Versions are provisional (see ROADMAP).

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
