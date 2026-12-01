# mc101/targets

`mc101-v1.82.json` — the only supported target. Defines the stock files (with hash provenance)
and the memory regions patches may use, each with a role (`stock_image`, `patch_free`, `reserved`,
`mmio`) and an evidence status (`verified`, `hardware-observed`, `upstream-claimed`,
`unverified`). `tools/firmware-analysis/mc1p_check.py` enforces it. Raising a region's status
requires evidence (see TG-008).
