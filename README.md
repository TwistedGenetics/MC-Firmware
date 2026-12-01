# Twisted Genetics MC-Firmware

Custom firmware engineering for the Roland **MC-101** (primary) and **MC-707** (secondary),
building on Ed Coffey's [MC-107](https://github.com/edco/mc-107) (`mc-101-boot` + MC1P patch SDK)
and RowdyVoyeur's [mc101-rex](https://github.com/RowdyVoyeur/mc101-rex) reverse engineering.

> **Status: v0.0.1 engineering foundation (in progress). No Twisted Genetics firmware exists
> yet, nothing has been tested on hardware, and nothing here should be installed on a device.**
> Read `docs/engineering/HARDWARE_TEST_CHECKLIST.md` before touching hardware.

## First objective — SD card capacity (Phase 1)

Find out *why* the MC-101 is specified for SDHC (≤32 GB) only, and extend it to 64 GB → 256 GB
(512 GB / 1 TB / 2 TB as research) **without modifying firmware if formatting alone is enough**.
Current state: root cause not determined; hypotheses and a discriminating test matrix are in
[`research/sd-card/SD_CAPACITY_ROOT_CAUSE_REPORT.md`](research/sd-card/SD_CAPACITY_ROOT_CAUSE_REPORT.md).

## What is in this repository

| Path | What |
|---|---|
| `docs/audits/MC107_UPSTREAM_ENGINEERING_AUDIT.md` | Audit of upstream MC-107 at the pinned commit |
| `research/sd-card/` | SD capacity root-cause report and test matrix |
| `docs/engineering/` | Issue register, hardware test checklist, ChatGPT handover |
| `docs/recovery/` | Stock firmware recovery requirements and limits |
| `docs/LICENSING_REVIEW.md` | Licence analysis (MPL-2.0 upstream; Roland material never distributed) |
| `mc101/targets/mc101-v1.82.json` | Memory map with per-region evidence status; expected stock hashes |
| `third_party/edco-mc-107/` | Byte-exact, hash-locked snapshot of upstream (minus the bootloader binary) |
| `tools/sd-card-testing/sdcap.py` | SD card capacity tests: inspect, locate (prove data lies beyond 32 GiB), fill/verify with wraparound diagnosis, test WAVs, snapshots |
| `tools/firmware-analysis/` | MC1P patch validator against the memory map; MC1X header reader |
| `tools/build/` | Deterministic baseline SD package; upstream rebuild harness |
| `tests/` | 51 host tests (stdlib only) |

## Quick start (host tools — no device needed)

```sh
python -m unittest discover -s tests -t .              # all host tests
python tools/upstream/snapshot.py verify               # upstream snapshot integrity
python tools/firmware-analysis/mc1p_check.py --target mc101/targets/mc101-v1.82.json \
       --core c0 third_party/edco-mc-107/patches/mc107-0.pat
python tools/sd-card-testing/sdcap.py geometry         # FAT32 maths for 32 GB…2 TB
python tools/sd-card-testing/sdcap.py --help
```

Python 3.11+; no third-party packages.

## Ground rules

* Never commit or distribute Roland firmware, dumps, keys or decrypted images. You supply your own stock firmware.
* No experimental firmware on hardware without the product owner's written approval of that exact build.
* Never flash MC-101 files onto an MC-707.
* "It compiles", "it boots" and "the card mounts" are not evidence of correctness — see `ENGINEERING_CHARTER.md`.

## Roles

Claude Code implements · ChatGPT independently reviews and sets acceptance criteria · the product
owner decides direction, approves installs and performs hardware tests.

## Licence

MPL-2.0 (`LICENSE`); upstream notices preserved — see `THIRD_PARTY_NOTICES.md` and `UPSTREAM.md`.
