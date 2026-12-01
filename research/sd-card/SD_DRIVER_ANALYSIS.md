# SD Driver Analysis: SDHI Controller and the mc-101-boot Driver (Stack S2)

Source: `edco/mc-101-re` @ `69bf1f0`, `mc-101-boot/core0/src/sd.rs` (1,305 lines), vendored at
`third_party/edco-mc-101-re/`. Evidence classes: **SRC** (source reading), **TST** (transcribed
host tests, `tests/rust/bootloader_capacity.rs`), **DOC** (external documentation), **UPS**
(upstream claim about Roland binaries), **HW** (none yet). Author: Claude Code, 2026-12-01; not
independently reviewed.

## 1. Controller identification

| Property | Finding | Evidence |
|---|---|---|
| Base address | `0x4000_5000` (`SDHI_BASE`) | SRC `memmap.rs` L203-204; UPS "verified from App1 ITCM0 (`*[0x6031_10E4] = 0x4000_5000`)" `sd.rs` L3 |
| Companion DMA | Peripheral FIFO at `0x4000_3000` (`SDHI_DMA_BASE`), driven by **DMAC0 channel 3** (`0x4000_1040`), IRQ 34 | SRC `memmap.rs` L205-206, `sd.rs` L30-32, L561-585 |
| Register family | Every register offset used is exactly **2×** the Linux `tmio_mmc` offset. This is the TMIO/Renesas-SDHI register set at a 32-bit stride (Linux "bus_shift = 1"). The register meanings also match: CMD-response-end / data-end status bits, command-busy flag, DMA enable bit 1, auto-stop "SEC" bit 8. | SRC + DOC (Linux `tmio_mmc.h`, below) |
| Manufacturer / model | **Not established.** Upstream calls it "Panasonic/Renesas SDHI". The TMIO cell family has been used by several vendors. The version register is unread. | — |
| Conflicting labels | The same address is called "System Interconnect & Remap" in mc101-rex and in `memmap.rs` L75. `mc-1r1/USB_STORAGE_HW.md` (an older trace) proposed `0x4006F000`. The SDHI identification is later and better supported (audit B-10). | SRC |

Offset correspondence. Linux values are from `drivers/mmc/host/tmio_mmc.h`. Mirrors consulted:
gem5 `7a7003b1` and gbmc `dev-6.0`, both linked in §9.

| Linux TMIO | Offset | ×2 | `sd.rs` constant |
|---|---|---|---|
| `CTL_SD_CMD` | 0x00 | 0x000 | `SD_CMD` L59 |
| `CTL_ARG_REG` | 0x04 | 0x008 | `SD_ARG0` L61 (+`SD_ARG1` 0x00C) |
| `CTL_STOP_INTERNAL_ACTION` | 0x08 | 0x010 | `SD_STOP` L63 |
| `CTL_XFER_BLK_COUNT` | 0x0A | 0x014 | `SD_SECCNT` L64 |
| `CTL_RESPONSE` | 0x0C | 0x018 | `SD_RSP10` L65 (…`SD_RSP76` 0x030) |
| `CTL_STATUS` (+STATUS2) | 0x1C | 0x038 | `SD_INFO1` L69 / `SD_INFO2` 0x03C |
| `CTL_IRQ_MASK` | 0x20 | 0x040 | `SD_INFO1_MASK` L71 |
| `CTL_SD_CARD_CLK_CTL` | 0x24 | 0x048 | `SD_CLK_CTRL` L73 |
| `CTL_SD_XFER_LEN` | 0x26 | 0x04C | `SD_SIZE` L74 |
| `CTL_SD_MEM_CARD_OPT` | 0x28 | 0x050 | `SD_OPTION` L75 |
| `CTL_SD_DATA_PORT` | 0x30 | 0x060 | `SD_BUF0` L76 |
| `CTL_DMA_ENABLE` | 0xD8 | 0x1B0 | `CC_EXT_MODE` L77 (bit 1 = DMA, cf. `DMA_ENABLE_DMASDRW BIT(1)`) |
| `CTL_RESET_SD` | 0xE0 | 0x1C0 | `SOFT_RST` L78 |
| `CTL_VERSION` | 0xE2 | 0x1C4 | *not used* → **identification probe target** (R-B1) |

Registers beyond the Linux set (`SD_PWR_CTRL` 0x1E4, `SD_EXT_MASK` 0x1F8, `CLK_EXT` 0x200,
`SD_SIZE_EXT` 0x20C) are SoC-specific extensions, known only from upstream RE (UPS).

## 2. Protocol support (S2)

| Aspect | Implementation | Lines | Assessment |
|---|---|---|---|
| Init | CMD0 → CMD8 (`0x1AA`) → ACMD41 loop (HCS=1 if CMD8 answered, voltage window `0xFC0000`, 1.5 s) → CMD2 → CMD3 → CMD9 → CMD7 → ACMD6(4-bit) → CMD16(512) → CMD6 high-speed attempt | L409-487 | Standard SD 2.0+ sequence. No UHS (S18R not requested), no XPC (SDXC power-saving default). Neither affects addressing or capacity. |
| SDSC / SDHC / SDXC | `is_sdhc` from OCR CCS bit 30; SDXC is handled as SDHC (same protocol) | L445 | Correct per SD spec: SDXC differs from SDHC in capacity range and default file system, not in addressing |
| Capacity | CSD v1/v2 decode → `u64` block count | L491-519 | Correct for v1/v2 (TST, 16/16). CSD v3 (SDUC) misdecoded (out of scope) |
| Addressing | SDHC/SDXC: block LBA; SDSC: `lba.wrapping_mul(512)` | L643 etc. | Correct to 2 TiB / 4 GiB respectively (TST) |
| Bus width | 1-bit for identification, 4-bit after ACMD6 succeeds (`SD_OPTION` bit 15) | L226, L466-469 | Falls back to 1-bit if ACMD6 fails |
| Clock | ~152 kHz identification (div 0x40); default speed div 0x00 (~19.5–25 MHz); high-speed bypass (~39–50 MHz) after CMD6 switch succeeds | L233-234, L471-477, L252-261, L304-335 | Frequencies are upstream estimates (UPS) |
| Transfers | PIO single/multi-block (CMD17/18/24/25 with auto-CMD12); DMA single/multi-block via DMAC0 CH3 | L984-1304, L637-942 | — |
| Max transfer | DMA burst field 16 bits × 32 B = 2 MiB per DMA; callers use ≤ 64 KiB (MSC) and ≤ 4 KiB (FS bounce); `SD_SECCNT` ≤ 128 everywhere | L565, L782, msc.rs L69 | Within limits (TST) |
| Timeouts | Command 500 ms; ACMD41 1.5 s; DMA 2 s (async) / 1 s (sync); write ACCESS_END 1 s; busy 500 ms. All against a `u64` millisecond clock | throughout; `time.rs` L32 | No wrap risk (u64). Long card-busy periods over 500 ms report Timeout |
| Error recovery | INFO2 error bits → `CmdError`; timeouts → `SD_STOP=0x0101` (stop), DMA stop, wait not-busy. No retry. No re-init on error. R1 status bits not checked (audit B-21) | e.g. L666-673, L815-820 | Adequate for a bootloader; not robust enough for a runtime filesystem driver |
| Card detect | `SD_INFO1` bit 5 | L975-978 | — |

## 3. Capacity arithmetic: where every value goes

```
CSD (CMD9) ──decode_csd_blocks──► block_count: u64           exact, ≤ 2^32 for 22-bit C_SIZE
   │                                    │
   │                                    ├─► SdCardInfo.block_count (u64)            sd.rs L139
   │                                    ├─► BlockDevice::block_count() -> u64       L980-982
   │                                    │      ├─► MSC READ CAPACITY(16): blocks-1 (u64)      msc.rs L515
   │                                    │      ├─► MSC READ CAPACITY(10): min(blocks-1, 2^32-1) L486
   │                                    │      ├─► MSC READ FORMAT CAPACITIES: min(blocks, 2^32-1) L527
   │                                    │      └─► LCD "MB": blocks/2048 as u32       main.rs L851
   │                                    └─► embedded_sdmmc::num_blocks(): min(blocks, 2^32-1) as u32  L966
   │                                           (not used by embedded-sdmmc 0.10.0 for bounds)
LBA (u32) from FS / MSC ──► sd_addr: SDHC lba | SDSC lba*512 ──► SD_ARG0/1 (16+16 bits)  L358-359
```

Decimal vs binary capacities (TST `csd_v2_decimal_gb_capacities`, `csd_v2_binary_gib_capacities`):
- Every value up to 2 TB decimal / 1 TiB binary decodes exactly.
- The "lost" capacity is less than one 512 KiB C_SIZE unit.
- No path saturates, wraps or truncates.
- The only saturation case is C_SIZE = 0x3FFFFF (exactly 2 TiB = 2³² sectors). There embedded-sdmmc sees one sector less, and READ CAPACITY(10) correctly hands over to (16).

## 4. Last-sector access and boundaries

- **Driver:** no range check. The card enforces the range: an out-of-range LBA makes the card answer with an error and send no data, so the transfer times out (audit B-21). The last valid LBA (`block_count − 1`) is addressed exactly (TST).
- **MSC:** no range check against capacity (audit B-20). A host following READ CAPACITY never goes beyond. A non-conforming host would get MEDIUM ERROR after a 1–2 s timeout.
- **FS (embedded-sdmmc 0.10.0):** does not check BPB TotSec against the MBR partition size or the device size. Reads stay where the FAT says (`EMBEDDED_SDMMC_ANALYSIS.md`).

## 5. Read/write implementations (four of each)

| Path | Used by | Transfer | Notes |
|---|---|---|---|
| `read_block` / `write_block` (PIO, 1 sector) | storage-mode MBR probe (main.rs L849) | CMD17 / CMD24 | 16-bit FIFO PIO |
| `read_blocks` / `write_blocks` (PIO, ≤128-sector chunks) | `hal::BlockDevice` users (none on the S2 boot path) | CMD18 / CMD25 + auto-CMD12; falls back to single-block on rejection | unchecked `lba + done` (B-22) |
| `read_blocks_sync_dma` / `write_blocks_sync_dma` (DMA, 8-sector bounce) | **embedded-sdmmc** (`.pat`/`.ini` loading) | DMAC0 CH3 → `FS_DMA_BUF` (SRAM0, B-11) → copy | the path every MC-107 boot uses |
| `read_blocks_dma` / `write_blocks_dma` (async DMA, ≤64 KiB) | **USB MSC** (`[MULTI FX]`) | DMAC0 CH3 ↔ SDRAM ping-pong `0x6010_0000` | overlapped with USB |

## 6. What this does and does not tell us about S1 and S3

- The register map and sequences in `sd.rs` were reverse-engineered from Roland's own code: App1 ITCM0 for registers, App0_UPD for DMA and init order (UPS). So S1 and S3 drive the **same controller**.
- It does **not** tell us how Roland's code decodes capacity, which FAT implementation it uses, or which limits it enforces.
- `mc-1r1/USB_STORAGE_HW.md` B.3 (UPS) locates **App1's own CSD capacity decode** at ITCM `0x01004DB0`. It records a card-type nibble that distinguishes type 2 ("SDHC") from types 0/1 (SDSC).
- Upstream annotates the SDHC path as "`[r2+0xA] >> 4` (22-bit CSD v2 `C_SIZE` block-count field, with `lsl #14` scaling path)". The halfword loads (`ldrh`) it quotes belong to the **SDSC** path. The instruction sequence for the SDHC path, and how App1 stores the CSD in RAM, are not published, so the quoted offset and shift cannot be checked against the CSD bit layout.
- Upstream therefore **claims** 22 bits, without the evidence needed to check it. A 16-bit extraction would still be a plausible design for an "SDHC only" product, because every SDHC C_SIZE fits in 16 bits. (Correction 2026-12-01: an earlier wording of this section attributed the halfword loads to the SDHC path.)
- This is the most specific lead so far for a stack-S3 capacity limit (§7). Confirming it needs disassembly of decrypted App1 (TG-016) or hardware observation (HT-020).

## 7. Discriminating signature for hypothesis H5-S3 (16-bit C_SIZE in App1)

If (and only if) App1 kept only the low 16 bits of C_SIZE, cards would appear as follows
(TST `hypothesis_16bit_c_size_signatures`; modelling only, not upstream code):

| Card (decimal) | Real C_SIZE | Low 16 bits | Apparent capacity |
|---|---|---|---|
| 32 GB | 0xEE6A | 0xEE6A | 32.00 GB (unchanged — the limit would be invisible on SDHC) |
| 64 GB | 0x1DCD5 | 0xDCD5 | **29.64 GB** |
| 128 GB | 0x3B9AB | 0xB9AB | **24.92 GB** |
| 256 GB | 0x77358 | 0x7358 | **15.48 GB** |
| 512 GB | 0xEE6B1 | 0xE6B1 | **30.96 GB** |
| 1 TB | 0x1D1A93 | 0x1A93 | **3.57 GB** |

HT-020 therefore records any capacity or free-space figure the MC-101 shows, and HT-026 records
the size the computer sees in stock `[PROJECT]` storage mode.
- If a 64 GB card appears as about 29.6 GB, that is strong evidence for this hypothesis.
- A full-size FAT32 volume on such a card would then risk writes landing at wrapped addresses. That is why HT-022 verifies the filler data after every device write.

## 8. Conclusion for S2

Nothing in S2's SD driver or USB MSC limits FAT32 SDXC operation up to 2 TB. The limits that
matter for S2 come from embedded-sdmmc (MBR only; FAT16/FAT32 only; no exFAT; BPB edge cases)
and from its read-only use: see `research/fat32/EMBEDDED_SDMMC_ANALYSIS.md`. **Hardware has not
confirmed any of this.**

## 9. References

- Linux `tmio_mmc.h` register definitions (mirrors): https://gem5.googlesource.com/arm/linux/+/7a7003b1da010d2b0d1dc8bf21c10f5c73b389f1/drivers/mmc/host/tmio_mmc.h ; https://gbmc.googlesource.com/linux/+/refs/heads/dev-6.0/drivers/mmc/host/tmio_mmc.h
- SD Association Physical Layer Simplified Specification (CSD v2.0 C_SIZE, OCR CCS, CMD6) — https://www.sdcard.org/downloads/pls/
- `edco/mc-101-re` @ `69bf1f0`: `mc-101-boot/core0/src/sd.rs`, `msc.rs`, `main.rs`, `shared/src/memmap.rs`; `mc-1r1/USB_STORAGE_HW.md`
