# Roadmap

Release numbers are provisional and do not imply completed functionality. Status legend:
☐ not started · ◐ in progress · ☑ done **with evidence** (link).

## v0.0.1 — Engineering foundation
* ☑ Repository structure, governance docs (this commit)
* ◐ Licensing review — analysis done (`docs/LICENSING_REVIEW.md` rev. 2, incl. mc-101-re, soobrosa, embedded-sdmmc); open: TG-001, TG-005, xorpatch vendoring (§5.2), licence confirmation
* ☑ Upstream pinned (`edco/mc-107@7dbdc11`, hash-locked snapshot; CI verifies)
* ◐ Upstream source audit — MC-107 static/host audit done (A-01 corrected in rev. 2); mc-101-boot source audit done (`docs/audits/MC101_BOOTLOADER_SOURCE_AUDIT.md`); **independent review required**
* ◐ Reproducible baseline — deterministic packaging of pinned patches ☑; `.pat` from-source rebuild ☐ (TG-003; needs product-owner firmware + toolchain); bootloader rebuild ◐ (Rust 1.98.0 matches length + ECB structure, not byte-proven: TG-001, CI runs 46554092778 / 46554431306)
* ◐ Recovery documentation — requirements written; **unverified on hardware** (HT-002, HT-050)

## v0.1.0 — SD card research
* ◐ SD controller/driver architecture — three SD stacks; controller identified at register level (TMIO/SDHI family, no vendor); S2 audited from source (`docs/architecture/MC101_STORAGE_ARCHITECTURE.md`); S1/S3 unknown (TG-012, TG-028)
* ◐ Capacity arithmetic regression tests (decimal GB + binary GiB, 4 GB–2 TB) ☑ host-side (`tests/rust/bootloader_capacity.rs`, 16 tests)
* ☐ Baseline card compatibility (HT-010 … HT-034) — **product owner**
* ◐ Root-cause report — rev. 2: S2 resolved at source level; S1/S3 conclusions await HT results

## v0.2.0 — Extended FAT32 support
* ☐ Fixes only if formatting is insufficient (no S2 change needed for capacity, report §9) · ☐ 64 GB validated · ☐ 128 GB validated · ☐ MC-107 features preserved
* ☐ Any write path through embedded-sdmmc needs a release containing `03adea3` first (TG-023)

## v0.3.0 — Large-capacity storage
* ☐ 256 GB full-capacity integrity · ☐ 512 GB / 1 TB investigation

## v0.4.0 — exFAT research
* ☐ Feasibility (code/RAM size, DMA/cache, reentrancy, real-time impact, licensing) · ☐ prototype only if justified

## v0.5.0 — Sample browser
* ☐ Large directories, sorting, search, indexing research (non-blocking for audio)

## v0.6.0 — MC-707 research
* ☐ Separate target; architecture comparison; storage subsystem

## Future
Native exFAT · sample memory (TG-010/TG-011 first) · direct-from-SD streaming (research) · verified MC-707 extensions.
