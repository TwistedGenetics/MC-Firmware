# mc-101-boot Bootloader Source Audit

| | |
|---|---|
| **Source** | https://github.com/edco/mc-101-re, subtree `mc-101-boot/` |
| **Pinned commit** | `69bf1f0797e69bafe645642e071059c2e1dc710d` (2026-11-28 23:57:30 +1100, edco, "Fix USB SOF/SET_CONFIG/SUSPEND IRQs, SysTick priority, and SDRAM DMA") |
| **Tree SHA of that commit** | `1d7c57d6ffc9ba70d9065f7aff5c67917b5bd88e`. The ChatGPT directive gave `69bf1f07…` as a "tree SHA". It is the **commit** SHA; recorded here to avoid confusion. |
| **Vendored copy** | `third_party/edco-mc-101-re/` (LICENSE, README.md, `mc-101-boot/` without `xtask/`), hash-locked in `third_party/edco-mc-101-re.lock.json` |
| **Related code reviewed** | `mc-1r1/` at the same commit (reference only); embedded-sdmmc **0.10.0** (see `research/fat32/EMBEDDED_SDMMC_ANALYSIS.md`) |
| **Date / author** | 2026-12-01, Claude Code. **Not independently reviewed.** |
| **Evidence classes** | source reading, host tests, CI builds, key-free ciphertext comparison, disassembly of upstream stubs. **No hardware evidence.** |
| **Hardware involvement** | None |

Line numbers below refer to files at the pinned commit (identical in the vendored copy), path
prefix `mc-101-boot/` omitted.

## 0. Correction to the previous audit

The MC-107 audit (A-01) and TG-001 said the mc-101-boot source was "not published". **That was
wrong.** The source has been public in `edco/mc-101-re` since commit `6b62129` (2026-11-24,
"Add/update mc-1r1 and mc-101-boot"). My earlier search only tried guessed repository names
(`edco/mc-101-boot` and close variants). It did not list the author's repositories, so it missed
`mc-101-re`. ChatGPT found the source. Lesson recorded in `CLAUDE.md`: list an author's
repositories before declaring source unavailable.

Provenance chain (from git history):
- `edco/mc-101-re` is the upstream of `RowdyVoyeur/mc101-rex`. RowdyVoyeur's PR #3 was merged as `c236612`.
- `mc101-rex` was forked **before** `mc-1r1/` and `mc-101-boot/` were added, so it does not contain them.

## 1. Inventory (pinned commit)

| File | Lines | Role |
|---|---|---|
| `core0/src/sd.rs` | 1,305 | SDHI host driver, CSD decode, PIO + DMA block I/O, `embedded_sdmmc::BlockDevice` impl |
| `core0/src/fs.rs` | 185 | FAT16/FAT32 read-only helper over embedded-sdmmc (file streaming, LFN fallback) |
| `core0/src/dmac.rs` | 32 | DMAC0 global reset/enable |
| `core0/src/msc.rs` | 766 | USB Mass Storage (BOT/SCSI) for `[MULTI FX]` storage mode |
| `core0/src/usb.rs` | 1,173 | USB device controller driver (embassy-usb) |
| `core0/src/main.rs` | 969 | Boot flow, `firmware.ini` handling, MC1P application, storage mode, fault handlers |
| `core0/src/c1a_stub.rs` | 275 | Core 1 image/patch staging and hooks into stock App1_Main |
| `shared/src/memmap.rs` | 249 | Memory/peripheral map constants |
| `shared/src/firmware_cfg.rs` | 491 | MC1P v2 verify/apply, `firmware.ini` parser, host tests |
| `core0/link.x` | 64 | Linker script (stub, ITCM0, SRAM0) |
| `Cargo.toml` / `Cargo.lock` | 17 / 891 | Workspace; dependencies with checksums |
| `ROADMAP.md` | 87 | Upstream plan/status (sizes stale: quotes 47,388-byte xorpatch) |
| `xtask/` (not vendored) | 740 | Host packager: C0A container, 3DES encryption, xorpatch generation |

**Licence:**
- The repository `LICENSE` is the MPL-2.0 text. Its SHA-256 `fab3dd6b…3e85` is identical to the copy in this repository.
- Every crate's `Cargo.toml` declares `license = "MPL-2.0"`.
- The README carries the Exhibit A notice with "Copyright 2026 Ed Coffey".
- Individual `.rs` files carry **no** per-file notice.
- MPL-2.0 Exhibit A allows the notice to sit in a LICENSE file when per-file notices are impractical.

**Verdict:** MPL-2.0, copyright Ed Coffey. See `docs/LICENSING_REVIEW.md` §5–§6.

## 2. Correspondence with the distributed binary (TG-001 stays open)

| Evidence | Finding | Class |
|---|---|---|
| Timing | The xorpatch in `edco/mc-107` last changed in `78e6b7a` (2026-11-28 23:48:26 +1100, "Fix USB_INT_STAT bit 26 (SOF 8kHz storm) vs bit 30 (SET_CONFIG) and bit 25 (SUSPEND)"). The nearest source commit is `69bf1f0`, **9 minutes later**, with a matching subject. | circumstantial |
| History granularity | mc-107 history holds **10** versions of the xorpatch (24–28 Nov), in 5 file sizes (47,388 / 47,420 / 48,908 / 51,468 / 52,236 bytes); 9 use MC1X v2, the first (`4c607c2`) an older layout. mc-101-re has only 3 commits touching mc-101-boot (`6b62129`, `77bd40c`, `69bf1f0`). Most distributed builds therefore have **no** published source commit (§2.1). *(Rev. 1 of this row said "5 builds"; that counted sizes, not files.)* | confirmed (git) |
| Extra change in source | The `69bf1f0` message also lists "SysTick priority" (`time.rs` +48/−4), which the mc-107 commit does not mention. Whether the final xorpatch includes it is unknown. | open |
| Build reproduction | Not possible in this sandbox (no `thumbv7em-none-eabihf` std, no crates.io access). Built on GitHub runners by the non-gating CI jobs `bootloader-rebuild` and `bootloader-rebuild-control`; results in §8. With **Rust 1.98.0**, `69bf1f0` gives a 51,972-byte binary (51,984 padded) whose length **and** ECB block-equality structure match the distributed payload. Every other toolchain tried, and the parent commit `77bd40c` with 1.98.0, differ. | CI build + key-free comparison |
| Second generation | With the same toolchain, the first source commit `6b62129` reproduces the length and structure of the **24 Nov** distributed generation (48,656 bytes; §2.1). Two independent source/binary pairs match with one toolchain, which strongly suggests upstream builds with Rust 1.98.0. | CI build + key-free comparison |
| Method calibration | The four 24 Nov payloads share **one** structure but their ciphertexts differ in 3–5 blocks. Their commit messages describe changed constants (staging address, boot shortcut). This shows on real data that the structure comparison **cannot** see constant-only edits. | measured (§2.1) |
| Key-free comparison | The payload is 3DES-**ECB** of `mc101-boot.bin` padded to 16 bytes (`xtask/src/main.rs` L65-67, L177). ECB keeps the pattern of repeated 8-byte blocks, so length and block-equality structure can be compared **without the key**. Pinned in `mc101/bootloader/xorpatch_ecb_fingerprint.json`: 51,984 bytes, 6,498 blocks, 6,247 unique, structure SHA-256 `da6a012d…d280`. A match is necessary, not sufficient, for identity. | tool + data |
| Structural plausibility | The ciphertext block `6b4c9a85 2c732831` occurs 67 times, all in the last 1.6 KiB. mc101-rex documents it as the ciphertext of an all-zero block under this key, so the payload has zero-filled tail regions. Blocks 20–31 repeat one value: fill after the entry stub. Blocks 34–95 repeat another: the vector table, consistent with `link.x`. | consistent |

**Conclusion:** `69bf1f0` built with Rust 1.98.0 is **very probably** the source of the distributed bootloader.
The rebuild matches the payload's length (51,984 bytes) and the position of every repeated
8-byte block (structure SHA-256 `da6a012d…d280`). The negative controls show the comparison
discriminates between toolchains and between commits that change code layout. The same toolchain
also reproduces an earlier generation from the earlier commit.

This is still **not byte identity**, and §2.1 shows why that matters: four distributed builds that
differ only in a few constants have identical structure. The shipped binary could therefore be
`69bf1f0` plus constant-only edits that were never committed. ECB equality structure cannot show
that two different plaintext blocks are the *same* different blocks. Byte identity needs either:
- the 3DES key: a stock C0A container and a boot-ROM dump, which is a TG-016 legal and hardware decision; or
- upstream confirmation of the exact commit and toolchain behind `78e6b7a`.

TG-001 therefore moves to **Independent review required**, not closed.

### 2.1 Every distributed payload against the published source

Fingerprints of all 10 xorpatch versions: `mc101/bootloader/xorpatch_history.json`. Rebuilds with
Rust 1.98.0 (CI run 46556385482).

| mc-107 commit | Date (+1100) | Payload (padded) | Structure SHA-256 | Published source reproducing length + structure |
|---|---|---|---|---|
| `78e6b7a` | 11-28 23:48 | 51,984 | `da6a012d…` | **`69bf1f0`** |
| `15fe5af` | 11-28 21:45 | 51,216 | `48e57e7b…` | none published |
| `ceff0d2` | 11-28 21:31 | 51,216 | `0674658e…` | none published |
| `1dd5791` | 11-24 23:10 | 48,656 | `1a5e07da…` | **`6b62129`** (structure shared by the 4 rows below and this one) |
| `0b08c62` | 11-24 23:00 | 48,656 | `1a5e07da…` | (`6b62129`: same structure) |
| `9cb1f71` | 11-24 22:51 | 48,656 | `1a5e07da…` | (`6b62129`: same structure) |
| `c907b60` | 11-24 22:36 | 48,656 | `1a5e07da…` | (`6b62129`: same structure) |
| `70e18a1` | 11-24 21:52 | 47,168 | `649b5f33…` | none published (payload byte-identical to `b0f8c24`) |
| `b0f8c24` | 11-24 21:33 | 47,168 | `649b5f33…` | none published |
| `4c607c2` | 11-24 01:07 | MC1X v1 | — | not analysed |

`77bd40c` (mc-101-re, 11-28 17:09) built with 1.98.0 gives 51,248 bytes and matches **no**
distributed payload.

**Calibration from real data.** The ciphertexts of the four 48,656-byte payloads differ from
`c907b60` in 3 blocks (`9cb1f71`, `0b08c62`) or 5 blocks (`1dd5791`), always at the same offsets,
with identical structure. Their commit messages describe constant changes: the Core 1 staging
window (`0x6160_0000` / `0x6170_0000`) and the USB storage shortcut (`[PROJECT]` → `[MULTI FX]`).
So a structure match cannot tell these builds apart.

**Which of the four does `6b62129` correspond to?** By content, `1dd5791`: `6b62129` (committed
33 minutes after it) uses `[MULTI FX]` (`main.rs` L209) and staging at `0x6160_0000`
(`c1a_stub.rs` L25). By the commit messages, `[MULTI FX]` arrived in `1dd5791` and
`0x6160_0000` was restored in `0b08c62`, so of the four only `1dd5791` has both. That is
circumstantial (commit messages, not binaries).

## 3. Boot behaviour relevant to recovery (`core0/src/main.rs`)

| Condition | Behaviour | Lines |
|---|---|---|
| `[MULTI FX]` held at boot | USB storage mode; App1_Main is never started | L216-218, L844-884 |
| `sd.mount()` fails (no card, init error) | Silently continues to **stock App1_Main, unpatched** | L228, L335 |
| `BootFs::open` fails (no MBR, GPT, exFAT type 0x07, unsupported partition type, FAT format error) | Silently boots stock, unpatched | L230-231, L335 |
| `/firmware/firmware.ini` missing, unreadable, >4,096 bytes or not UTF-8 | Silently boots stock, unpatched | L67, L233-234 |
| A listed `.pat` is missing, too large, fails CRC/framing, or any WRITE's expected CRC mismatches | **Halts** with an LCD message (`ERR: C0A PATCH`, …) | L254-256, L319-321, L431-458, `fault_halt` L636 |
| Panic, e.g. divide-by-zero in embedded-sdmmc's BPB parser | **Halts**: "FAULT: PANIC" | L910-913 |

This answers two questions left open in `docs/recovery/STOCK_FIRMWARE_RECOVERY.md` §4.2, **from
source**. Whether the distributed binary behaves this way depends on §2.
- Removing or renaming `firmware.ini` gives an unpatched stock boot.
- A bad `.pat` halts the boot; recover by fixing or removing the card.

## 4. Findings

Classification as in the MC-107 audit: confirmed defect / potential risk / verified
(host-side) / unverified claim / research requirement.

### Verified functionality (host-side reading + transcribed tests)

**B-01: CSD capacity decode is correct for SDSC, SDHC and SDXC.** `sd.rs` L491-519:
- The SDHI response holds CSD bits [127:8], shifted down 8 bits.
- `CSD_STRUCTURE` is read from r3[23:22].
- v2 `C_SIZE` = `(r1 >> 8) & 0x3F_FFFF`: all 22 bits.
- Capacity is computed in `u64`: `(c_size + 1) * 1024`.

`tests/rust/bootloader_capacity.rs` builds CSD registers from the SD-spec bit positions and
checks the transcribed decode. It covers:
- every decimal capacity from 4 GB to 2 TB and every binary capacity from 4 GiB to 1 TiB;
- each C_SIZE bit individually, and no leakage from neighbouring fields;
- the 0xFFFF/0x10000 boundary (no 16-bit truncation);
- v1 cards of 1, 2 and 4 GB.

16/16 tests pass (§7).

**B-02: High-capacity detection and addressing.**
- The OCR CCS bit (bit 30) sets `is_sdhc` (L445).
- SDHC/SDXC use block addressing with the LBA passed through (L643 and the five other sites). The last sector of a 2 TB card is addressed correctly.
- SDSC byte addressing (`lba.wrapping_mul(512)`) is exact up to 4 GiB, which covers every standard SDSC card.

**B-03: The capacity saturation is harmless for real cards.**
- `num_blocks()` returns `block_count.min(u32::MAX)` (L964-968).
- Every decimal capacity up to 2 TB is below 2³² sectors, so it never saturates.
- Only the theoretical C_SIZE = 0x3FFFFF (exactly 2 TiB) saturates. It then loses one sector.
- embedded-sdmmc 0.10.0 never calls `num_blocks()` on this path (§ EMBEDDED_SDMMC_ANALYSIS), so the saturated value is not used for bounds anyway.

**B-04: USB MSC capacity reporting follows SBC.**
- READ CAPACITY(10) reports `min(blocks−1, 0xFFFFFFFF)`. The value 0xFFFFFFFF tells the host to use (16).
- READ CAPACITY(16) reports the exact `u64` (msc.rs L476-524).
- READ FORMAT CAPACITIES reports the number of blocks (L526-538).

**B-05: MC1P application verifies everything first, then applies.** `apply_c0a_patch`
calls `verify_mc1p` (all WRITE CRCs) before `apply_mc1p` (main.rs L455-473), and Core 1
patches are verified at staging (L538-567). Upstream's own host tests pass: 2 in `shared` + 3 in
`xtask`, run from the upstream checkout with `cargo test` on Rust 1.97.0.

**B-06: The SD controller is a TMIO/SDHI-family register layout at `0x4000_5000`.**
- Source claim: `sd.rs` L1-11 and `memmap.rs` L198-206 say "Panasonic/Renesas SDHI". The register map was "verified from App1 ITCM0 (`*[0x6031_10E4] = 0x4000_5000`)", with the companion DMA at `0x4000_3000`.
- Independent check: every offset `sd.rs` uses is exactly twice the Linux `tmio_mmc` offset (13 of 13: CMD, ARG, STOP, SECCNT, RESPONSE, INFO1/2, masks, CLK_CTRL, SIZE, OPTION, DATA_PORT, DMA_ENABLE `0xd8→0x1B0`, RESET `0xe0→0x1C0`).
- The bit meanings also match: RESP_END/ACCESS_END, CMD_BUSY, DMA enable bit 1, STOP SEC bit 8.
- The layout is therefore **consistent with** a TMIO-family cell accessed with a 32-bit stride.
- **No manufacturer or model is claimed.** The cell's version register (TMIO `CTL_VERSION`, here `0x4000_51C4`) has not been read.

Detail: `research/sd-card/SD_DRIVER_ANALYSIS.md`.

### Confirmed defects

**B-10: Documentation conflict — `0x4000_5000` has two names.**
- `memmap.rs` L75 names it `REMAP_BASE` ("System Interconnect & Bus Remap") and L204 names it `SDHI_BASE`.
- mc101-rex `docs/system_architecture_and_boot_flow.md` §2.1 also calls it "System Interconnect & Remap".
- `mc-1r1/USB_STORAGE_HW.md` B.4 places "SDHI0" at `0x4006F000` in the Core 1 view, from an older trace.
- The later SD driver, its `App1` evidence and the probe values (`probe_results.md`: `+0x00 = 0x18`, plausibly the last command, CMD24) favour SDHI at `0x4000_5000`.
- The other labels are stale. Low severity (documentation); it matters to anyone using the older maps.

**B-11: The FS DMA bounce buffer lives in SRAM0, not SDRAM.**
- `sd.rs` L128-133 calls `FS_DMA_BUF` an "SDRAM bounce buffer".
- It is a plain `static mut` in `.bss`, which `link.x` L47-54 places in SRAM0 (`0x2000_0000`).
- `usb.rs` L83-85 says its own DMA is kept out of SRAM0 deliberately.
- `.pat` loading works on upstream hardware, which is evidence that DMAC0 channel 3 into SRAM0 works.
- The comment, and the design rule it implies, are inconsistent. Low.

**B-12: Upstream ROADMAP sizes are stale.** `ROADMAP.md` quotes `mc101-boot.xorpatch` at 47,388 bytes; the shipped file is 52,236 bytes. Low.

### Potential risks

**B-20: No LBA range check in USB MSC READ(10)/WRITE(10).** (Low)
- `msc.rs` L561-586 and L640-678 use the host's LBA without comparing it with the card capacity.
- An out-of-range request reaches the card, which rejects it. The data phase then times out (about 1–2 s) and the host gets MEDIUM ERROR (`0x03/0x11` or `0x0C`) rather than ILLEGAL REQUEST / LBA OUT OF RANGE (`0x05/0x21`).
- The advance `lba += first_blocks` is plain `u32` arithmetic and could wrap to LBA 0, but only after a *successful* read within 65,535 sectors of 2³². The transcribed test shows that needs C_SIZE ≥ 0x3FFFC0, at the very top of the 22-bit field. No decimal capacity up to 2 TB reaches it.
- Correction if we ever ship our own MSC: check `start + count <= block_count`, and return 0x05/0x21.

**B-21: R1 card-status bits are ignored.**
- `send_cmd`/`send_cmd_dma` return the R1 response, but data commands never inspect it (e.g. L659, L797, L1130).
- Card-reported errors such as OUT_OF_RANGE, ADDRESS_ERROR or CC_ERROR surface only as controller errors or timeouts.
- Diagnostics are poorer, but no silent success was found: a missing data phase always times out. Low.

**B-22: Unchecked `u32` additions in the PIO multi-block paths.** `lba + done` (L1118, L1220) and `lba + i` (L1134, L1238) wrap silently in release builds (overflow checks are off by default). Callers keep within the card, so this is not reachable today. Low.

**B-23: A misaligned DMA buffer is not rejected.** `read_blocks_dma` and `write_blocks_dma` (L637, L696) require 32-byte-aligned buffers by comment only. The current callers use aligned SDRAM ping-pong buffers. Low.

**B-24: CSD_STRUCTURE 2/3 (SDUC) falls into the v1 decode path** (L501-518) and produces a wrong capacity. SDUC (>2 TB) is out of scope. The behaviour is pinned by a test. Low.

**B-25: A corrupted or mismatched boot sector can halt MC-107 boot.**
- embedded-sdmmc 0.10.0 divides by `blocks_per_cluster` without a zero check (`fat/bpb.rs` L39).
- Example: an exFAT boot sector inside a partition typed 0x0B/0x0C. Bytes 11–63 are zero there, so the parser divides by zero.
- Rust panics on division by zero even in release builds, and mc-101-boot then shows "FAULT: PANIC" (main.rs L910).
- A normal exFAT card has type 0x07 and is rejected cleanly, giving a stock boot.
- Recovery: remove the card. Low.

**B-26: `fault_halt` on a bad `.pat` blocks normal use until the card is fixed.** This is the safe choice (no partial patching); see §3. Info.

**B-27: Patch addresses are not range-checked on the device.**
- `firmware_cfg.rs` validates framing and CRCs (L89-166).
- `main.rs` L460-472 then writes, copies and fills arbitrary physical addresses. MC1P `flags` is read (L104) but never validated.
- This is the device-side confirmation of TG-007. Our `mc1p_check.py` enforces the region map before packaging.
- Medium, because the bootloader trusts the card completely (TG-017).

**B-28: `firmware.ini` silently drops input.**
- Paths that are invalid (>96 bytes, `..`, backslash) are dropped (L263-277).
- Patches beyond four per core are dropped (L13, L307-313).
- Unknown keys and sections are ignored.
- Our parser now models this and reports every drop (`tools/firmware-analysis/tgfw/inifile.py`).
- Matters as soon as we ship more than four modular patches. Medium (process).

**B-29: The bootloader writes outside its own regions while booting.**
- `c1a_stub.rs` L20-28 uses `0x6160_0000–0x616F_FFFF` (Core 1 patch staging), `0x6180_0000` (staged idm1), `0x61A0_0000–0x61EF_FFFF` (5 MiB temp) and a code "cave" in the App1_Main image at `0x602D_2B00` (`CAVE02_BASE`).
- The cave lies inside App1's initialised-data range in the mc101-rex map. It relies on that range being unused padding (TG-008).
- Hardware-observed working upstream. Medium (shares TG-008's evidence gap).

### Unverified claims

- The register-map provenance ("verified from App1 ITCM0", "App0_UPD 0x6000…" addresses throughout `sd.rs`) refers to Roland binaries we do not have decrypted. These are upstream-claimed.
- Hardware verification statements (`sd.rs` L646 "Hardware-verified on MC-101"; upstream ROADMAP MSC status) are not verified on the product owner's unit.

### Research requirements

- **R-B1:** Read the SDHI version register (`0x4000_51C4`) on hardware. A read-only probe could use the existing mc-101-boot display or a SysEx dump. Requires product-owner approval.
- **R-B2:** Rebuild and compare (§8): done; 1.98.0 is CONSISTENT. Remaining: ask upstream to confirm the commit and toolchain behind `78e6b7a`'s xorpatch, and to add a `rust-toolchain.toml` (C-7).
- **R-B3:** Upstream issue candidates: B-10, B-11, B-12, B-20, B-28; embedded-sdmmc upgrade (E-01 in the embedded-sdmmc analysis).

## 5. mc-1r1 comparison (same commit)

| File | Relation to mc-101-boot | Notes |
|---|---|---|
| `core0/src/sd.rs` | **byte-identical** (`diff` empty; SHA-256 `ec4f7ae0…1572` for both) | Same driver, same findings |
| `shared/src/memmap.rs`, `core0/src/dmac.rs` | identical / identical except one doc line | — |
| `core0/src/fs.rs` | differs | mc-1r1 adds `ArbitratedSd`, which refuses FS I/O while USB MSC owns the card (a useful pattern), plus `write_root_file`. That function would use embedded-sdmmc 0.10.0's allocator, which has the past-end-of-volume defect. It is not called anywhere at this commit. |
| `core0/src/msc.rs` | differs | mc-1r1 keeps the ping-pong buffers as `static mut`; mc-101-boot puts them at a fixed SDRAM address (`0x6010_0000`) |
| `USB_STORAGE_HW.md` (mc-1r1 only) | superseded in part (B-10) | Still valuable: locates App1's **own** CSD capacity decode at ITCM `0x01004DB0` (stack S3); see the storage architecture document |

Neither copy has a fix the other lacks for capacity handling. The arbitration in mc-1r1's `fs.rs`
is worth adopting in any future firmware that mixes FS access with MSC.

## 6. Proposed corrections (none applied; upstream code is unmodified)

| ID | Correction | Where | Priority |
|---|---|---|---|
| C-1 | Bump embedded-sdmmc past `03adea3` (allocator stays inside the volume), or vendor the fix, before any **write** path uses it | mc-1r1 / future firmware | before any FS write feature |
| C-2 | Validate `blocks_per_cluster != 0` and `non_data_blocks < total_blocks` before dividing or subtracting (upstream embedded-sdmmc) | BPB parse | Low |
| C-3 | MSC: LBA range check + ILLEGAL REQUEST sense | `msc.rs` | Low |
| C-4 | Reject MC1P records outside an allow-list, and non-zero flags | `firmware_cfg.rs` / `main.rs` | Medium |
| C-5 | Reject (not drop) invalid paths and >4 patches; show an LCD message | `firmware_cfg.rs` | Medium |
| C-6 | Check R1 status bits on data commands | `sd.rs` | Low |
| C-7 | Add `rust-toolchain.toml` pinning the toolchain used for releases (1.98.0 reproduces the current payload structure, §8.1) | repo | Medium (reproducibility) |

Spec §9 and the directive's rule apply: **no change to the SD driver is proposed for capacity
reasons.** Nothing in S2's driver limits FAT32 SDXC up to 2 TB.

## 7. Test evidence (actual output, this environment)

```
$ rustc --edition 2021 --test tests/rust/bootloader_capacity.rs -o /tmp/bootcap && /tmp/bootcap
running 16 tests
test csd_v1_sdsc_capacities ... ok
test csd_structure_2_sduc_is_misdecoded_through_v1_path ... ok
test csd_v2_2tib_top_of_22_bit_field_saturates_u32_paths ... ok
test csd_v2_binary_gib_capacities ... ok
test csd_v2_decimal_gb_capacities ... ok
test csd_v2_every_bit_of_c_size_is_used ... ok
test csd_v2_neighbouring_fields_do_not_leak_into_c_size ... ok
test csd_v2_no_16_bit_truncation_at_sdhc_sdxc_boundary ... ok
test dma_burst_field_for_all_used_transfer_sizes ... ok
test hypothesis_16bit_c_size_signatures ... ok
test msc_read10_lba_advance_cannot_wrap_for_cards_below_c_size_0x3fffc0 ... ok
test sdhc_block_addressing_passes_lba_through_to_last_sector ... ok
test sdsc_byte_addressing_fits_for_2gb_and_wraps_only_beyond_4gib ... ok
test storage_mode_megabytes_display ... ok
test v0_10_allocates_past_end_even_when_space_is_free_at_the_start ... ok
test v0_10_allocates_past_end_of_full_volume ... ok
test result: ok. 16 passed; 0 failed   (rustc 1.97.0)

upstream (edco/mc-101-re @69bf1f0), host, Rust 1.97.0:
  shared:  parse_firmware_ini_both_cores ... ok; verify_and_apply_mc1p_roundtrip ... ok   (2 passed)
  xtask:   bl_encoding_matches_stock_preinit, c0a_header_matches_app0_layout,
           des3_roundtrip_and_sha256 ... ok                                              (3 passed)
```

Two of my own assertions were wrong on the first run and were corrected against the arithmetic:
- the MSC wrap threshold is 0x3FFFC0, not 0x3FFFBF;
- an out-of-volume cluster can *start* inside the volume's unused tail sectors and extend past the end.

The tests now encode the corrected facts.

## 8. Reproducible build

| Item | Value | Source |
|---|---|---|
| Target | `thumbv7em-none-eabihf` (hard-float ABI; `enable_fpu()` at boot) | `.cargo/config.toml` L2, `xtask` L9 |
| Linker | `rust-lld`, `-C linker-flavor=ld.lld` (since `77bd40c`) | `.cargo/config.toml` L4-8 |
| Profile | `opt-level="z"`, `lto=true`, `codegen-units=1`, `panic="abort"` | `Cargo.toml` L13-17 |
| Toolchain | **not pinned** (no `rust-toolchain.toml`). Lower bound: embedded-sdmmc 0.10.0 needs Rust ≥ 1.87 (edition 2024). Rust **1.98.0** reproduces the payload structure (§8.1) | embedded-sdmmc CHANGELOG 0.10.0; CI |
| Dependencies | `Cargo.lock` pins 100 packages with checksums, e.g. embedded-sdmmc 0.10.0 `3fc3ac32…ca30`, embassy-executor 0.10.0, embassy-usb 0.6.0 | `Cargo.lock` |
| Build steps | `cargo build --release --target thumbv7em-none-eabihf -p mc101-boot` → objcopy `-O binary` → pad to 16 bytes | `xtask` L49-67 |
| Memory placement | entry stub at `0x00FFFF00` (0x100 bytes), `.itcm` from `0x0100_0000` (≤ `0x0105_0000`, assertion), `.data`/`.bss` in SRAM0 `0x2000_0000` (≤ 128 KiB, assertion) | `link.x` |
| Packaging | appended to stock App1_Main at `0x6035_65B0`; `bl` hook at `0x6000_001C`; C0A header CRC over the decrypted payload; 3DES-ECB with a key from the boot ROM. Requires Roland firmware **and** a boot-ROM dump: **not done here**. | `xtask` L80-247 |
| Expected plaintext size | 51,984 bytes after padding (= MC1X `boot_len`) | xorpatch header |
| Rebuild results | See the table below | CI runs 46554092778, 46554431306, 46556385482 |

### 8.1 Rebuild results (GitHub-hosted `ubuntu-24.04`, `cargo build --release --locked`)

`.bin` = `llvm-objcopy -O binary` output (from the toolchain's own `llvm-tools`). "Padded" is
the length after padding to 16 bytes, which is what the payload contains. The comparison is
`tools/firmware-analysis/boot_fingerprint.py compare` against
`mc101/bootloader/xorpatch_ecb_fingerprint.json`.

| Source | rustc (commit, LLVM) | `.bin` bytes | Padded | `.bin` SHA-256 | Structure SHA-256 | Result |
|---|---|---|---|---|---|---|
| `69bf1f0` | 1.97.0 (`2d8144b78`, LLVM 22.1.6) | 52,196 | 52,208 | `0982160b…0246` | `7d9259da…78fa` | DIFFERENT |
| `69bf1f0` | **1.98.0 (`88d9e12ae`, LLVM 22.1.8)** | **51,972** | **51,984** | `10c89097…dc39` | **`da6a012d…d280`** | **CONSISTENT** |
| `69bf1f0` | 1.99.0 (`b940084d7`, LLVM 23.1.1) | 51,916 | 51,920 | `b12ef45f…8b53` | `6acc8b34…7343` | DIFFERENT |
| `69bf1f0` | 1.100.0 (`0ef1bc386`, LLVM 23.1.5) | 51,908 | 51,920 | `1f5a3ea9…1135` | `fc81f5c3…282b` | DIFFERENT |
| `69bf1f0` | 1.100.1 (`20ddd0171`, LLVM 23.1.5) | 51,652 | 51,664 | `c40e6fc7…8c8e` | `b8a5ce51…d44d` | DIFFERENT |
| `77bd40c` (control) | 1.98.0 | 51,244 | 51,248 | `69c05e47…cd65` | `cadcb1a2…c597` | DIFFERENT (expected) |
| `6b62129` (control) | 1.98.0 | 48,644 | 48,656 | `fb354556…6638` | `1a5e07da…c2a` | DIFFERENT from current payload; **matches the 24 Nov generation** (§2.1). Run 46556385482, after the job gained `binutils-arm-none-eabi` (the first attempt failed: pre-`77bd40c` config links with `arm-none-eabi-ld`) |
| Pinned payload | — | — | 51,984 | — | `da6a012d…d280` | reference |

Full 1.98.0 rebuild fingerprint: 6,498 blocks, 6,247 unique, 77 repeated groups, identical to
the pinned values.

**Determinism:** each toolchain produced the same `.bin` SHA-256 in three separate CI runs
(46554092778, 46554431306, 46556385482; 1.98.0 = `10c89097…dc39` each time). The build is
deterministic for a fixed toolchain and lock file.

**What this proves and what it does not:**
- It shows the source plus Rust 1.98.0 and the locked dependencies are *sufficient* to produce
  a binary with the same size and the same repeated-block layout as the distributed one.
- The toolchain matters: the binary size moves by up to 544 bytes between releases.
- It does not show byte identity (see §2 and the calibration in §2.1).

### 8.2 Hand-assembled code verified by disassembly

`c1a_stub.rs` L231-255 holds two Thumb routines as raw halfwords. They were disassembled with
`llvm-objdump --triple=thumbv7em` and decode as the comments describe:
- `exact_stub`: `push {r4,lr}`; three literal loads (dst, src, len); a word-copy loop
  (`ldr r4,[r1],#4` / `str r4,[r0],#4` / `subs r3,#4`); return `len` in r0; `pop {r4,pc}`.
- skip stub: `mov r0,r3; bx lr`.

No defect found. Class: disassembly evidence.

No rebuilt bootloader will be installed on hardware without product-owner approval (directive §7).
