# CLAUDE.md — instructions for Claude Code in this repository

You are the implementation engineer. ChatGPT is the independent engineering authority. The product
owner decides direction, approves installs and runs hardware tests. The master specification is
the product owner's "Master Firmware Development and Engineering Specification"; `ENGINEERING_CHARTER.md`
summarises its binding rules.

## Never
* Commit or distribute Roland firmware (`RPG69_*`, `MC707_*`), extracted/decrypted images, ROM or
  flash dumps, key material, personal samples/projects, or credentials.
* Edit files under `third_party/` (byte-exact, hash-locked). Copy out, keep notices, mark modifications.
* Mark independent review, hardware testing or product-owner approval as done without evidence.
* Write or propose writes to MC-101 SPI flash sector 0, or use Sub-CPU update mode.
* Flash or instruct flashing of experimental firmware without written approval naming the exact build.
* Share code between MC-101 and MC-707 targets without documented compatibility evidence.
* Bypass validation (e.g. force a mount, skip a CRC, widen a region) to make something work.
* Silence compiler warnings to get a build through.
* Invent addresses, symbols, register layouts, citations or test results.

## Always
* Record evidence for every address/symbol (`docs/reverse-engineering/EVIDENCE_STANDARD.md`).
* Validate every `.pat` with `tools/firmware-analysis/mc1p_check.py` against the target file.
* Build Cortex-M4 code with `-mcpu=cortex-m4 -mthumb` (not cortex-m7 — TG-004).
* Use fixed-width types and checked arithmetic in firmware code; no dynamic allocation in audio paths.
* Run `python -m unittest discover -s tests -t .` before committing.
* Update `docs/engineering/ISSUE_REGISTER.md` and `docs/engineering/CHATGPT_HANDOVER.md` at each milestone.
* Distinguish documentation / disassembly / simulation / hardware evidence in every report.
* Before declaring any source or document "not public", list the author's repositories
  (`gh repo list <owner>`, or the owner's GitHub page) and search code; guessed repository names are
  not enough. (Lesson from TG-001 / A-01: mc-101-boot lived in `edco/mc-101-re`.)
* Also run the Rust host tests before committing:
  `rustc --edition 2021 --test tests/rust/bootloader_capacity.rs -o /tmp/bootcap && /tmp/bootcap`.
* Keep decryption / key-derivation tooling (e.g. mc-101-re `xtask/`) out of the repository until the
  product owner decides TG-016.

## Layout
`mc101/` and `mc707/` are separate targets. `common/` only for code proven portable. Host tools in
`tools/`, stdlib-only Python unless a dependency is justified and pinned.
