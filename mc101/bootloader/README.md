# mc101/bootloader

The MC-101 boots MC-107 patches through Ed Coffey's **mc-101-boot**, installed by flashing a
modified `RPG69_C0A_up.bin` produced by the upstream web patcher. It is SD stack **S2** in the
SD root-cause report.

**Source:** public in `edco/mc-101-re` (MPL-2.0), pinned at `69bf1f0` and vendored unmodified in
`third_party/edco-mc-101-re/mc-101-boot/` (without `xtask/`). An earlier revision of this file
said the source was not public; that was wrong (bootloader audit §0).

This directory holds **no bootloader code of our own**. Twisted Genetics will not fork, rebuild for
release or replace the bootloader without a specific need and product-owner approval. A
bootloader is the highest-risk component in the chain, and no capacity reason to change it was
found (root-cause report §9).

## Files

| File | What it is |
|---|---|
| `xorpatch_history.json` | The same fingerprint for all 10 versions of the xorpatch in mc-107's history (MC1X v1 entry not analysed), plus file and payload SHA-256s. |
| `xorpatch_ecb_fingerprint.json` | Key-free fingerprint of the bootloader payload inside upstream's `docs/mc101-boot.xorpatch` (mc-107 @ `7dbdc11`, SHA-256 `0465c4de…a4de`): padded length 51,984 bytes, 6,498 blocks, 6,247 unique, 77 repeated groups, structure SHA-256 `da6a012d…d280`. Contains no ciphertext or plaintext. |

Create and compare fingerprints with `tools/firmware-analysis/boot_fingerprint.py`:

```sh
python3 tools/firmware-analysis/boot_fingerprint.py xorpatch path/to/mc101-boot.xorpatch
python3 tools/firmware-analysis/boot_fingerprint.py compare mc101-boot.bin \
    --pinned mc101/bootloader/xorpatch_ecb_fingerprint.json --history mc101/bootloader/xorpatch_history.json
```

`CONSISTENT` means the same padded length and the same pattern of repeated 8-byte blocks, which
3DES-ECB preserves. It is necessary, **not sufficient**, for byte identity.

## Current correspondence evidence (TG-001; independent review required)

A Rust **1.98.0** rebuild of `69bf1f0` is `CONSISTENT` with the distributed payload. Rust 1.97.0,
1.99.0, 1.100.0, 1.100.1 and the parent commit `77bd40c` are `DIFFERENT`. With the same toolchain
the first commit `6b62129` matches the 24 Nov distributed generation. Four distributed builds that
differ only in constants share one structure, which is the method's blind spot. Tables and
SHA-256s: `docs/audits/MC101_BOOTLOADER_SOURCE_AUDIT.md` §2.1, §8.1.

**No rebuilt bootloader is to be installed on hardware** without written product-owner approval
naming that exact build.
