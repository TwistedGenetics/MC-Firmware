# sdk

The MC1P v2 patch SDK is currently consumed **unmodified** from the pinned upstream snapshot:
`third_party/edco-mc-107/sdk/` (`mkpatch.py`, linker scripts, `stock_c0.ld`). Keeping it in
`third_party/` makes MPL-2.0 provenance auditable. Twisted Genetics SDK extensions (stricter region
validation, Cortex-M4 build flags, patch metadata) will live in this directory as separate files,
or as clearly marked modified copies.

Differences we already apply on the host side: `tools/firmware-analysis/mc1p_check.py` validates
containers against `mc101/targets/*.json` (the upstream reference verifier does not bounds-check —
audit A-07).
