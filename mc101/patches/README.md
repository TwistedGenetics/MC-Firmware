# mc101/patches

Twisted Genetics MC-101 patches will live here, one directory per patch ID (e.g.
`TG-P0001-<slug>/`), each with `patch.json` (metadata below), sources, and tests. **None exist yet**
— Phase 1 first establishes whether any firmware change is needed at all.

Required metadata (spec §17): `id`, `description`, `target` (`mc101-v1.82`), `firmware_sha256`,
`sites[]` (address or validated symbol, expected-bytes CRC-32 or instruction signature, replacement),
`justification`, `memory` (regions + bytes, must validate against `mc101/targets/*.json`),
`registers_clobbered`, `dependencies`, `conflicts`, `side_effects`, `regression_tests[]`,
`rollback`, `status`, `evidence[]` (RE record IDs).

The baseline (upstream MC-107) patches are consumed unmodified from `third_party/edco-mc-107/patches/`.
