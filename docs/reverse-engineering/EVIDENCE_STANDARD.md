# Reverse-Engineering Evidence Standard

No address, symbol, register, structure layout or behavioural claim may be used in a patch, a
linker script or a target file without an evidence record. Spec §21: "Do not use undocumented
addresses without recording the supporting reverse-engineering evidence."

## Evidence record (one per fact; store under `docs/reverse-engineering/records/`)

```yaml
id: RE-0001
fact: "fw_get_ms at 0x6001CC51 (Thumb) returns system milliseconds"
device: MC-101
firmware: "1.82 (RPG69_C0A sha256 ebdb8d98…8cf6)"
image: App1_Main_decrypted.bin           # never committed; identify by sha256 only
image_sha256: "<sha256>"
method: disassembly | xref | dynamic (on-device) | documentation | upstream-claimed
tool: "Ghidra 11.x / llvm-objdump 18 / ..."
location: "0x6001CC50..0x6001CC5E"
signature: "<instruction bytes or CRC-32 of the original bytes used for patch verification>"
reasoning: "short explanation of why the fact follows from the evidence"
status: upstream-claimed | unverified | verified | hardware-observed
reviewed_by: "<ChatGPT review id / none>"
```

## Rules

1. **Upstream claims are imported with status `upstream-claimed`.** They become `verified` only
   when this project reproduces the evidence.
2. **Patch sites** require a validated signature (expected bytes' CRC-32 in the MC1P WRITE record,
   or instruction-pattern check) so the patcher rejects unexpected firmware (spec §17).
3. **Proprietary bytes** in records are limited to short instruction signatures needed to
   identify a site. Never paste disassembly listings of Roland code beyond what identifies the site.
4. **Memory regions** used for new code/data need evidence of non-use by stock firmware for
   every code path, not just "it booted" (audit A-09).
5. **Hardware-observed** facts cite the hardware test record (`tests/hardware/results/…`).
