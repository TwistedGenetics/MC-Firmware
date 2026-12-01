# Engineering Charter

Priority order (spec): **engineering correctness, hardware safety, data integrity and preservation
of audio functionality take priority over development speed.**

## 1. Authority

| Role | Holder | Decides |
|---|---|---|
| Implementation | Claude Code | how to implement; proposes |
| Independent engineering authority | ChatGPT | reviews, acceptance criteria, verification of claims |
| Product owner | Twisted Genetics | direction, features, hardware modifications, firmware installs, releases |

No role marks another role's step as complete.

## 2. Evidence

Every technical claim is tagged with its evidence class: **DOC** (manufacturer/standards),
**DIS** (disassembly), **SIM** (host simulation), **HW** (physical hardware test, with record),
**PRE** (precedent from other products), **UPS** (upstream claim). Reports state which classes
support each conclusion. Absence of evidence is reported as such.

## 3. Definition of done (any feature)

1. Root cause / design documented with evidence.
2. Smallest change that achieves it; every modified check explained (spec §9).
3. Host tests pass; patches validate against the target memory map with zero errors.
4. Patch metadata complete (spec §17); patcher rejects unsupported firmware.
5. Independent review recorded (`docs/engineering/CHATGPT_HANDOVER.md` → review outcome).
6. Hardware checklist executed by the product owner with records.
7. Product-owner approval recorded in the issue register.

"Compiles", "boots", "mounts", "a small project saved" are explicitly **not** done (spec §10, §18).

## 4. Safety invariants

* Stock recovery path must remain intact: no writes to flash sector 0; recovery card ≤32 GB SDHC.
* Prefer SD-card-loaded patches (mc-101-boot) over internal flash changes.
* No experimental feature enabled by default.
* Never overwrite reserved, unknown or in-use memory; "free" regions need evidence (TG-008).
* Destructive tests only on expendable cards with disposable data.
* MC-101 and MC-707 are separate targets; never cross-flash.

## 5. Change control

* Every patch: unique ID, target, firmware version, expected-bytes signature, justification,
  register/memory use, dependencies, side effects, regression tests, rollback (spec §17).
* Upstream re-syncs: update `third_party/` only via `tools/upstream/snapshot.py lock`, re-run the
  audit checks, update `UPSTREAM.md`.
* Release numbers are provisional and do not imply functionality.
