# Roadmap

Release numbers are provisional and do not imply completed functionality. Status legend:
☐ not started · ◐ in progress · ☑ done **with evidence** (link).

## v0.0.1 — Engineering foundation
* ☑ Repository structure, governance docs (this commit)
* ◐ Licensing review — analysis done (`docs/LICENSING_REVIEW.md`); open: TG-001, TG-005, licence confirmation
* ☑ Upstream pinned (`edco/mc-107@7dbdc11`, hash-locked snapshot; CI verifies)
* ◐ Upstream source audit — static/host audit done (`docs/audits/…`); **independent review required**
* ◐ Reproducible baseline — deterministic packaging of pinned patches ☑; from-source rebuild ☐ (TG-003; needs product-owner firmware + toolchain)
* ◐ Recovery documentation — requirements written; **unverified on hardware** (HT-002, HT-050)

## v0.1.0 — SD card research
* ◐ SD controller/driver architecture — three SD stacks identified; controller unidentified (TG-012)
* ☐ Baseline card compatibility (HT-010 … HT-028) — **product owner**
* ◐ Root-cause report — hypotheses + matrix written; conclusions await HT results

## v0.2.0 — Extended FAT32 support
* ☐ Fixes only if formatting is insufficient · ☐ 64 GB validated · ☐ 128 GB validated · ☐ MC-107 features preserved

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
