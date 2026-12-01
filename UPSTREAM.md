# Upstream

## Pinned baseline

| Repository | Commit | Date | How used |
|---|---|---|---|
| https://github.com/edco/mc-107 | `7dbdc11c28d535cdaf7a873857be19dea8a0e925` | 2026-11-30 23:28:55 +1100 | Vendored byte-exact in `third_party/edco-mc-107/` (minus `docs/mc101-boot.xorpatch`) |
| https://github.com/RowdyVoyeur/mc101-rex | `721b088012b3f8fd85e2e421915ab6b9753f0909` | 2026-11-22 21:20:41 +0000 | Reference only; its `8-track/manifest/sites.json` is an input of the upstream build |
| mc-101-boot (Ed Coffey) | — | — | **Source not public.** Present only as encrypted payload in upstream's xorpatch (SHA-256 `0465c4de…a4de`) |

Upstream history is shallow-cloned here; upstream may rewrite history, which is why the snapshot is
vendored with a per-file hash lock rather than referenced as a submodule.

## Policy

* `third_party/` is never edited. CI (`tools/upstream/snapshot.py verify`) fails on any change.
* Twisted Genetics modifications to upstream files are made on copies outside `third_party/`,
  keep the original notice, add a modification line, and are listed in `THIRD_PARTY_NOTICES.md`.
* Re-sync procedure:
  1. Clone upstream at the new commit; diff against the snapshot; read every change.
  2. Replace `third_party/edco-mc-107/` (excluding the xorpatch), run
     `python tools/upstream/snapshot.py lock --upstream <url> --commit <sha> --commit-date <iso>`.
  3. Run all tests; re-run audit checks (`mc1p_check.py` on new `.pat` files; licence headers).
  4. Update this file, the audit (new section), the target file if memory use changed, and the handover.
  5. Independent review before the new baseline is used for hardware tests.

## Upstream contact items

* Request mc-101-boot source (TG-001).
* Confirm licence/authorship of `sample_chop.c`, `button_nav.c` (TG-005).
* Report: stale ROADMAP sizes (TG-002), `-mcpu=cortex-m7` (TG-004), stale C comments (TG-006),
  reference verifier bounds checks (TG-007), missing LICENSE file.
