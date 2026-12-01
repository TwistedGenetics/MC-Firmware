# firmware-analysis

* `mc1p_check.py` — validate MC1P v2 containers against a target memory map (roles, bounds,
  wraparound, overlaps, copy-source hazards). Exit 0 = clean.
* `xorpatch_info.py` — print the header of an mc-101-boot MC1X xorpatch (expected stock/output
  SHA-256, lengths). Metadata only; does not apply patches.
* `tgfw/` — library (stdlib only).

Planned: Ghidra/`llvm-objdump` helper scripts for evidence records (no proprietary output committed).
