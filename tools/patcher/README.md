# tools/patcher (design notes — no code yet)

Goal (spec §19): extend the MC-107 browser patcher into a Twisted Genetics configuration utility.

Requirements carried from the audit:
* Runs entirely locally (browser or CLI); never uploads firmware.
* Identifies device + firmware by SHA-256 against `mc101/targets/*.json`; refuses unknown firmware.
* Every packaged file (`.pat`, `.ini`, bootloader) pinned by SHA-256 (fixes TG-021).
* Every `.pat` validated against the target memory map before packaging.
* Feature selection with dependency/conflict checks; experimental features off by default with warnings.
* Emits a manifest (versions, hashes, source commit) and install + recovery instructions.
* Will not redistribute mc-101-boot until its source is available (TG-001).
