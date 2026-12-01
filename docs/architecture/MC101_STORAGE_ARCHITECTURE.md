# MC-101 Storage Architecture: the Three SD Stacks

Status keys: **SRC** = read in published source (mc-101-boot @ `69bf1f0`). **UPS** = upstream
reverse-engineering claim about Roland binaries. **TST** = host test in this repo. **HW** = not
yet. Nothing here is validated on the product owner's hardware.

The source of S2 is now public. That does **not** establish anything about S1 or S3, which are
Roland code. The three stacks are treated as independent systems (ChatGPT directive §8).

```
                       ┌─────────────────────── one SD host controller ───────────────────────┐
                       │  TMIO/SDHI-family register layout @ 0x4000_5000 (SRC; layout matches  │
                       │  Linux tmio_mmc ×2), companion DMA FIFO 0x4000_3000 via DMAC0 CH3      │
                       └───────────────▲──────────────────────▲──────────────────────▲─────────┘
                                       │                      │                      │
 S1  Roland App0 updater ──────────────┘                      │                      │
     flash sector 0, [SHIFT] at power-on                      │                      │
     reads RPG69_*_up.bin from card root                      │                      │
     code: Roland (encrypted App0_UPD) — not inspectable      │                      │
                                                              │                      │
 S2  mc-101-boot (MC-107) ────────────────────────────────────┘                      │
     appended to C0A container; runs before App1_Main                                │
     driver sd.rs + embedded-sdmmc 0.10.0 (FAT16/32, MBR, read-only)                  │
     [MULTI FX]: USB MSC of raw sectors (msc.rs)                                      │
     code: PUBLIC (MPL-2.0), vendored third_party/edco-mc-101-re                      │
                                                                                      │
 S3  Roland App1_Main runtime ────────────────────────────────────────────────────────┘
     projects, samples, browser, SD CARD FORMAT, [PROJECT] USB Storage mode
     code: Roland (encrypted C0A) — not inspectable without decryption (TG-016)
```

## S1 — App0 SD updater (Roland)

| Property | Known | Status |
|---|---|---|
| Location | Flash sector 0 (`App0`, `App0_UPD`); never modified by MC-107 | UPS (mc101-rex `boot_rom_analysis.md` §3.4) |
| Trigger | `[SHIFT]` held at power-on | UPS / Roland docs |
| Controller programming | mc-101-boot's DMA channel, IRQ and init order were copied from `App0_UPD` (`sd.rs` comments citing `App0_UPD 0x6000…`) | UPS via SRC comments |
| Capacity / FS limits | **Unknown.** Precedent: Roland requires 4–32 GB cards for SP-404MK2 system updates even after that product's runtime gained SDXC support | PRE |
| Policy | Recovery card is always ≤ 32 GB SDHC, FAT32, formatted on the MC-101 | project rule |

## S2 — mc-101-boot (published source)

| Property | Finding | Status / ref |
|---|---|---|
| Driver | SDHI driver; CSD v1/v2 decode to a `u64` block count; SDHC/SDXC block addressing; DMA and PIO paths | SRC `sd.rs`; TST 16/16 |
| Capacity limits in the driver | **None found** up to 2 TB. Saturation only at exactly 2 TiB | SRC + TST |
| Filesystem | embedded-sdmmc 0.10.0: MBR only, partition types 0x04/0x06/0x0B/0x0C/0x0E, FAT16/FAT32, **no exFAT, no GPT**. Read-only use | SRC (`research/fat32/EMBEDDED_SDMMC_ANALYSIS.md`) |
| Behaviour when the card is unusable | Silently boots **stock App1_Main without patches**. Halts on a bad `.pat` or on a panic (corrupt BPB, E-02); hangs on a directory-cluster loop (E-06) | SRC `main.rs` L228-335, L636, L910; embedded-sdmmc analysis §3 |
| USB MSC | Raw-sector bridge; capacity reported via READ CAPACITY(10)/(16) per SBC | SRC `msc.rs` L476-538 |
| Distributed binary | Rebuilt from `69bf1f0` with Rust 1.98.0, it **matches the distributed payload's length and ECB block structure**. Four other toolchains and the parent commit differ. Consistent, not byte-proven | CI runs 46554092778 / 46554431306; audit §2, §8.1 |

## S3 — App1_Main runtime (Roland)

| Property | Known | Status |
|---|---|---|
| Driver location | App1 Core 0 ITCM kernel. SD device object pointer cell `0x6031_10E4` holds `0x4000_5000` (the SDHI base) | UPS (`sd.rs` L3; `mc-1r1/USB_STORAGE_HW.md` B.3) |
| **CSD capacity decode** | ITCM `0x0100_4DB0`, App1 file offset `0x31754C` (= `0x312B9C + (0x01004DB0 − 0x01000400)`). Card-type nibble selects SDHC (type 2) or SDSC (types 0/1). Upstream annotates the SDHC path as the "22-bit CSD v2 `C_SIZE`" field (`[r2+0xA] >> 4`, `lsl #14` scaling) but publishes no instruction sequence; the `ldrh` loads it quotes are on the SDSC path. **Whether all 22 bits survive is not verified.** | UPS (`mc-1r1/USB_STORAGE_HW.md` B.3) |
| Filesystem | Unknown. The same trace calls the owner a "FatFs/diskio module", but also states that no FatFs strings or code were localised. Treat as unidentified | UPS, contradictory |
| File-service entry points | ITCM kernel veneers (`0x6001A0EE` → `0x01004D2E`, `0x01012056` file read); `CPlaySdCard` ctor `0x6003E46C`; mount UI `0x6005AE20` | UPS |
| USB Storage mode | `[PROJECT]` at power-on; config "VASVMS" descriptor at `0x602CA7B0` | UPS |
| Capacity / FS limits | **Unknown.** Roland specification: "SDHC supported" | DOC |

### The most specific S3 lead: C_SIZE width (hypothesis H5-S3)

Upstream's annotation says 22 bits. If App1 nevertheless kept only 16 bits of C_SIZE, a 64 GB card would appear as about 29.6 GB, a 128 GB card
as about 24.9 GB, and a 256 GB card as about 15.5 GB (table in `research/sd-card/SD_DRIVER_ANALYSIS.md` §7).
Under this hypothesis:
- reads and writes on a full-size FAT32 volume could alias low addresses;
- this would be the highest-severity failure (data corruption), so HT-022 checks the filler data after every device write.

**Unconfirmed**: it needs either the disassembly route (TG-016) or the HT-020/HT-026 capacity
observations.

## Interaction rules that follow

1. A card must satisfy **all three** stacks to be useful with MC-107:
   - S2 to start MC-107;
   - S3 for daily use;
   - S1 only for recovery. Use a separate recovery card.
2. S2 accepts only MBR + FAT16/FAT32 type IDs. **Large cards for MC-107 must be MBR, single partition type `0x0C`, FAT32.**
3. If S2 cannot read the card, the unit still boots, but as **stock**. "No 8-track" after a card change means S2 rejected the card. It does not mean a crash.
4. S2 never writes the filesystem. Only S3 does, plus the host computer through either MSC mode.
5. Two MSC implementations exist: stock `[PROJECT]` and mc-101-boot `[MULTI FX]`. Each has its own path to the card. Test both (HT-026, HT-032).
