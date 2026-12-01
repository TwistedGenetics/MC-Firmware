# Upstream

## Pinned baseline

| Repository | Commit | Date | How used |
|---|---|---|---|
| https://github.com/edco/mc-107 | `7dbdc11c28d535cdaf7a873857be19dea8a0e925` | 2026-11-30 23:28:55 +1100 | Vendored byte-exact in `third_party/edco-mc-107/` (minus `docs/mc101-boot.xorpatch`) |
| https://github.com/RowdyVoyeur/mc101-rex | `721b088012b3f8fd85e2e421915ab6b9753f0909` | 2026-11-22 21:20:41 +0000 | Reference only; its `8-track/manifest/sites.json` is an input of the upstream build |
| https://github.com/edco/mc-101-re | `69bf1f0797e69bafe645642e071059c2e1dc710d` | 2026-11-28 23:57:30 +1100 | `LICENSE`, `README.md`, `mc-101-boot/` (minus `xtask/`) vendored byte-exact in `third_party/edco-mc-101-re/`. Probable source of the bootloader in mc-107's xorpatch (SHA-256 `0465c4de…a4de`): Rust 1.98.0 rebuild matches length and ECB structure (TG-001) |
| https://github.com/rust-embedded-community/embedded-sdmmc-rs | `v0.10.0` (`10edd5a`); develop `03adea3` | — | Reference; short expressions transcribed into `tests/rust/bootloader_capacity.rs` |
| https://github.com/soobrosa/mc101-firmware-re | `800241673bc0db59b4f67ba9579f3ecf38029b63` | 2026-08-17 | Reference only. **No licence**: nothing imported (TG-030) |

**Correction (2026-12-01):** rev. 1 of this file said the mc-101-boot source was not public. It has
been public in `edco/mc-101-re` since `6b62129` (2026-11-24); the earlier search only tried guessed
repository names. Before declaring any source unavailable, list the author's repositories.

Upstream history is shallow-cloned here; upstream may rewrite history, which is why the snapshot is
vendored with a per-file hash lock rather than referenced as a submodule.

## Policy

* `third_party/` is never edited. CI (`tools/upstream/snapshot.py verify`) checks every
  `third_party/*.lock.json` and fails on any change.
* Twisted Genetics modifications to upstream files are made on copies outside `third_party/`,
  keep the original notice, add a modification line, and are listed in `THIRD_PARTY_NOTICES.md`.
* Re-sync procedure:
  1. Clone upstream at the new commit; diff against the snapshot; read every change.
  2. Replace the snapshot directory (excluding the xorpatch for mc-107, `xtask/` for mc-101-re), run
     `python tools/upstream/snapshot.py lock --name <dir> --upstream <url> --commit <sha> --commit-date <iso> [--tree <sha>] [--subset <paths>]`.
  3a. For mc-101-re: re-run the rebuild comparison (CI `bootloader-rebuild`) and the Rust capacity
     tests; update the transcription line numbers in `tests/rust/bootloader_capacity.rs`.
  3. Run all tests; re-run audit checks (`mc1p_check.py` on new `.pat` files; licence headers).
  4. Update this file, the audit (new section), the target file if memory use changed, and the handover.
  5. Independent review before the new baseline is used for hardware tests.

## Upstream contact items

* Confirm the mc-101-re commit and Rust toolchain behind mc-107 `78e6b7a`'s xorpatch; suggest a
  `rust-toolchain.toml` (TG-001, TG-024).
* Report to edco/mc-101-re: B-10/B-11/B-12 documentation (TG-029), C-3 MSC range check (TG-026),
  C-4 MC1P allow-list (TG-007), C-5 ini rejection (TG-027), embedded-sdmmc upgrade past `03adea3` (TG-023).
* Report to embedded-sdmmc-rs (if not already tracked): BPB zero/underflow checks (E-02), directory
  loop detection (E-06); ask about a release containing `03adea3`.
* Confirm licence/authorship of `sample_chop.c`, `button_nav.c` (TG-005).
* Report: stale ROADMAP sizes (TG-002), `-mcpu=cortex-m7` (TG-004), stale C comments (TG-006),
  reference verifier bounds checks (TG-007), missing LICENSE file.
