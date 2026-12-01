# SD Card Capacity — Root Cause Research Report (MC-101)

| | |
|---|---|
| **Status** | **Root cause NOT determined.** Hypotheses ranked; discriminating tests designed; no hardware results yet. |
| **Firmware in scope** | Stock MC-101 v1.82; upstream MC-107 @ `7dbdc11` (mc-101-boot inside) |
| **Author / date** | Claude Code, 2026-12-01 — **not independently reviewed** |
| **Hardware tests performed** | **None** |
| **Firmware modified** | **No** — spec §8: do not modify firmware if formatting resolves the limit |

## 1. Summary

1. Roland's published specification for the MC-101 is "SD Card (SDHC supported)". It does not
   state *why* larger cards are excluded. **[documentation]**
2. The SD Association defines SDHC as >2 GB–32 GB with FAT32 as the default file system, and
   SDXC as >32 GB–2 TB with **exFAT** as the default. **[documentation — sdcard.org]**
3. SDHC and SDXC cards share the same high-capacity protocol: CSD structure version 2.0, 22-bit
   `C_SIZE`, capacity = (C_SIZE + 1) × 512 KiB, block (sector) addressing. A host driver that
   implements SDHC correctly therefore already speaks to SDXC cards at the protocol level unless it
   deliberately rejects them. **[documentation — SD Physical Layer Simplified Specification]**
4. Because a factory-new SDXC card arrives exFAT-formatted, a device with a FAT-only file system
   will refuse it *even if every lower layer works*. This is the most common reason consumer
   devices quote a 32 GB limit, and it can be bypassed by re-formatting the card as FAT32.
   **[inference from 2+3; not yet tested on the MC-101]**
5. Whether the MC-101 has *additional* limits — an explicit capacity check in the SD driver,
   implementation caps in its FAT32 code, 32-bit arithmetic faults, mount-time scans that become
   too slow — **is unknown.** The SD driver and FAT code are inside the encrypted `App1_Main`; no
   public reverse engineering identifies the SD host controller or its driver.
   **[absence of evidence — searched mc101-rex docs and MC-107 sources]**
6. Under MC-107 there are **three independent SD stacks**, each with its own limits (§3). A card
   that works with stock App1_Main can still fail under MC-107 (bootloader) or in recovery
   (App0 updater).

**Current best hypothesis (unconfirmed):** the dominant limit is the file system (no exFAT), with
an unknown risk of FAT32 implementation limits above some cluster count. The baseline test matrix
in §6 is designed to confirm or refute this cheaply, without modifying firmware.

## 2. Evidence classes

| Code | Class | Used here |
|---|---|---|
| DOC | Manufacturer / standards documentation | Roland spec page; SDA capacity page; SD Physical Layer Simplified Spec; Microsoft FAT/exFAT docs |
| DIS | Disassembly of the relevant firmware | **None yet** — SD code is in encrypted App1_Main (see §7) |
| SIM | Host simulation | FAT32 geometry maths and synthetic sparse images (`tools/sd-card-testing`) — validates *tools and arithmetic*, not the MC-101 |
| HW | Physical hardware test | **None yet** — see `docs/engineering/HARDWARE_TEST_CHECKLIST.md` |
| PRE | Precedent from other products | Roland SP-404MK2, Windows 2000 fastfat — suggestive only |

## 3. Where SD access happens (three stacks)

| # | Stack | Runs when | Code location | Inspectable? | Relevance |
|---|---|---|---|---|---|
| S1 | **App0 SD updater** | `[SHIFT]` at power-on | SPI flash sector 0 (stock, never modified) | Only after dumping flash sector 0 (hardware procedure, mc101-rex) | **Recovery path.** Must keep working; assume ≤32 GB SDHC only. |
| S2 | **mc-101-boot** (MC-107) | Every MC-107 boot; `[MULTI FX]` USB MSC | Appended to C0A container; Rust source `sd.rs`, FAT reader, `msc.rs` | **No** — source not public (audit A-01) | Reads `/firmware/firmware.ini` + `.pat` before App1_Main runs. If it cannot read a large card, MC-107 does not start. |
| S3 | **App1_Main** (stock runtime) | Normal operation; `[PROJECT]` USB Storage mode | Encrypted C0A payload, Core 0 | Only after decryption (needs boot-ROM dump, see §7) | Projects, samples, browser, format function. The user-visible capacity limit. |

Precedent (PRE): Roland's SP-404MK2 gained 4 GB–1 TB SDHC/SDXC support in system program 3.00,
yet Roland still requires a 4–32 GB card *for system updates* on that product — i.e. its update
path kept the older limit after the runtime was extended. The MC-101 recovery card should be
assumed to need ≤32 GB SDHC FAT32 regardless of anything this project achieves for S3.
Source: https://support.roland.com/hc/en-us/articles/4408066121243

## 4. Layer-by-layer analysis

### 4.1 Hardware (SD host controller)

* **Not identified.** mc101-rex's master address map lists SYSCTRL, DMAC0/1, QSPI0/1, the
  cipher engine, audio DMA, the DSP block and a CRC peripheral — **no SD/SDIO/MMC controller**.
  Upstream MC-107 README mentions a USB bridge at `0x40080900` but nothing for SD.
* What we can say from standards (DOC): an SDXC card must operate in Default Speed / High Speed
  at 3.3 V on a host that never requests 1.8 V signalling (UHS-I is optional for the host), so
  voltage and bus mode are not, by themselves, reasons to reject SDXC. The ACMD41 `XPC` bit
  (SDXC power control) defaults to the low-power setting when a host leaves it 0, which can limit
  performance but not addressing.
* Bus width, clock, DMA and timeouts: unknown. Relevant to performance (Phase 4), not to capacity
  — **unless** a timeout scales with card size (e.g. an erase/format or a mount-time FAT scan).
* **Hardware-limit hypothesis H1 is considered unlikely** but is cheaply tested by §6 test B
  (a 64 GB card with a small partition: a host that cannot talk to SDXC cards fails here).

### 4.2 Firmware SD driver (S2, S3)

Unknown in detail. The failure mechanisms below are typical of embedded SD drivers and are each
mapped to a test that would expose them:

| Mechanism | Signature on hardware | Discriminating test |
|---|---|---|
| Explicit reject of `C_SIZE` above the SDHC range, or of "capacity > 32 GB" | Card not detected / "no card" for **every** >32 GB card, *independent of partition size* | §6 test B |
| CSD v2 `C_SIZE` read as 16 bits instead of 22 | Capacity reported modulo 32 GiB; reads/writes beyond the first ~32 GiB alias to the start | B passes, C fails with *aliased* blocks (sdcap verify) |
| Byte addresses in 32-bit (`lba * 512` in u32) | Already broken on SDHC >4 GB; the MC-101 accepts 32 GB cards, so this is **unlikely in the main data path**, but may survive in rarely used paths (format, free-space display, MSC) | free-space display vs computer; MSC full-capacity verify |
| u32 sector count | Overflows only at exactly 2 TiB (C_SIZE + 1 = 2²² → 2³² sectors) | theoretical; 2 TB cards are slightly smaller |
| Capacity-scaled timeout | Larger/slower cards time out at mount or format | boot-to-ready timing per card |

### 4.3 Partition handling

Unknown. Constraints for test media: **MBR, single primary partition, type `0x0C` (FAT32 LBA)**,
1 MiB or 4 MiB aligned start. Tests that use GPT, type `0x07`, multiple partitions or no partition
table ("superfloppy") are separate, later rows in the matrix. `sdcap inspect` records the exact
layout of every test card so that results can be attributed correctly.

### 4.4 File system

* **exFAT:** assumed unsupported by stock firmware (Roland documents SDHC/FAT32 only). Phase 2.
* **FAT32 theoretical limits (DOC):** 32-bit sector counts → ~2 TB at 512-byte sectors; max file
  size 4 GiB − 1; 65,536 32-byte entries per directory (long names consume several); the "32 GB
  FAT32 limit" is a limit of the Windows *format utility*, not of the file system — Microsoft
  documents that Windows mounts larger FAT32 volumes created elsewhere.
* **Implementation caps (PRE):** Microsoft documents that the Windows 2000 FAT32 driver supported
  at most 4,177,918 clusters (≈127.5 GB at 32 KiB clusters). This is not a FAT32 limit, but it
  is direct evidence that real implementations add their own caps. The MC-101's FAT code may
  have a cap of its own; the test matrix straddles this value deliberately.

FAT32 geometry for nominal capacities (SIM; `python tools/sd-card-testing/sdcap.py geometry`;
4 MiB partition offset, 32 reserved sectors, 2 FATs; real cards are slightly smaller):

| Card | Cluster | Clusters | Each FAT | Free-cluster bitmap | Valid FAT32 | > 4,177,918 |
|---|---|---|---|---|---|---|
| 32 GB | 32 KiB | 976,195 | 3.7 MiB | 119 KiB | yes | no |
| 64 GB | 32 KiB | 1,952,519 | 7.5 MiB | 238 KiB | yes | no |
| 128 GB | 32 KiB | 3,905,167 | 14.9 MiB | 477 KiB | yes | no |
| 128 GB | 64 KiB | 1,952,822 | 7.5 MiB | 238 KiB | yes | no |
| 256 GB | 32 KiB | 7,810,464 | 29.8 MiB | 953 KiB | yes | **yes** |
| 256 GB | 64 KiB | 3,905,708 | 14.9 MiB | 477 KiB | yes | no |
| 512 GB | 32 KiB | 15,621,057 | 59.6 MiB | 1.9 MiB | yes | **yes** |
| 1 TB | 32 KiB | 30,509,999 | 116.4 MiB | 3.6 MiB | yes | **yes** |
| 2 TB | 32 KiB | 61,020,128 | 232.8 MiB | 7.3 MiB | yes | **yes** |

Consequences worth testing on hardware:

* **Mount-time cost.** If App1_Main does not trust FSInfo and counts free clusters by reading the
  whole FAT, mount time grows with the FAT size (×8 from 32 GB to 256 GB at the same cluster size).
* **RAM cost.** If it keeps a free-cluster bitmap or caches FAT sectors, memory grows with
  capacity; the MC-101 has 32 MiB of SDRAM shared by both cores (mc101-rex), much of it sample
  memory. A failure here might look like a crash or missing samples, not an SD error.
* **64 KiB clusters** halve the cluster count but are outside what Microsoft calls widely
  supported; included only as a discriminator (§6 test E), not as a recommended format.

## 5. Hypotheses

| ID | Hypothesis | Prior | Confirmed by | Refuted by |
|---|---|---|---|---|
| H1 | SD host hardware cannot operate SDXC cards | Low | B fails for all SDXC cards (no card detected) | B passes |
| H2 | Driver rejects cards by capacity (CSD) | Medium | B fails, card OK in a computer | B passes |
| H3 | exFAT unsupported (FS layer) | High | A fails ("unformatted"/not recognised) while C passes | A passes |
| H4 | FAT32 implementation cap (clusters / FAT size / volume size) | Medium | C passes at 64 GB, fails at 128/256 GB; E separates clusters from bytes | C passes at 256 GB with full-capacity verify |
| H5 | Address truncation / wraparound beyond 32 GiB | Low–Medium | C mounts but `sdcap verify` reports **aliased** blocks or device-written files land wrong | D (beyond-boundary write/read) passes |
| H6 | Mount/format scales badly (time or RAM) | Medium | boot-to-ready time or failures grow with card size | flat timing |
| H7 | mc-101-boot (S2) limits differ from App1_Main (S3) | Medium | stock passes C, MC-107 fails to boot from same card | MC-107 boots and loads `.pat` from the card |
| H8 | App0 updater (S1) is SDHC-only | High | `[SHIFT]` update fails from a >32 GB card | succeeds (do **not** rely on it either way) |

## 6. Baseline test matrix (no firmware modification)

Full procedures, risk levels and recovery steps are in `docs/engineering/HARDWARE_TEST_CHECKLIST.md`.
Every card is first qualified on a computer (`sdcap fill` + `sdcap verify` across its whole
capacity) so that counterfeit or faulty cards are not mistaken for MC-101 limits.

| Test | Card layout (created on a computer, recorded with `sdcap inspect`) | Stock 1.82 | MC-107 baseline |
|---|---|---|---|
| **A** | SDXC card as delivered (exFAT, factory layout) | HT-020 | HT-030 |
| **B** | SDXC card, MBR, **one 30 GiB FAT32 partition** at the start, rest unallocated | HT-020 | HT-030 |
| **C** | SDXC card, MBR, **full-size FAT32**, 32 KiB clusters | HT-020/021/022 | HT-030 |
| **D** | Layout C after `sdcap fill --until-used-gib 33` (free space starts beyond 32 GiB): device writes + reads beyond the boundary, proven with `sdcap locate` | HT-022/023 | HT-031 |
| **E** | 128/256 GB full-size FAT32 with **64 KiB** clusters (discriminates cluster-count caps from volume-size caps) | HT-024 | later |
| **F** | Layout C, card full; then fragmented free space | HT-025 | later |
| **G** | Layout C via USB storage mode (`[PROJECT]` stock; `[MULTI FX]` MC-107) — computer-side full-capacity verify through the device | HT-026 | HT-032 |
| **H** | The device's own SD CARD FORMAT applied to a >32 GB card (expendable card): what does it create? (`sdcap inspect`) | HT-027 | — |
| **Control** | 32 GB SDHC card formatted by the MC-101 | all | all |

Capacities: 64 GB first, then 128 GB, then 256 GB (spec priorities). At least two manufacturers
per capacity where available. 512 GB / 1 TB only after 256 GB passes in full.

**What "supported" means** (spec §10): a capacity is not supported until test D passes (device
writes beyond 32 GiB and near the end of the partition, reads them back after power cycles, with
SHA-256 agreement and no aliasing), plus F and G, with no unexpected changes anywhere else on the
card (`sdcap snapshot`/`compare`). Mounting, browsing and saving a small project are **not** enough.

## 7. Firmware analysis route (if baseline testing shows a firmware limit)

The SD driver and FAT code run on Core 0 inside `App1_Main`, which is 3DES-encrypted in the
Roland update container. Upstream decrypts it with mc101-rex tooling that derives the key from a
dump of the MC-101 boot ROM; the boot ROM dump requires flashing a modified Core 1 image that
exposes a SysEx memory dumper. Before going down this route the product owner must decide on:

1. **Hardware risk** — an extra firmware flash of a modified C1A image (official update path; the
   unencrypted C1A can be re-flashed with stock).
2. **Legal position** — decrypting firmware is circumvention of a technical measure in many
   jurisdictions, with interoperability exceptions that vary (see `docs/LICENSING_REVIEW.md` §6).
   No key material, ROM dump or decrypted image may ever be committed or distributed.

If approved, the analysis plan is: locate the SD driver via its MMIO base (cross-referencing
register-access clusters outside the known peripheral map), the CMD8/ACMD41/CMD9 sequences
(constants `0x1AA`, OCR HCS bit 30), CSD parsing (`C_SIZE` extraction width), the FAT32 mount
code (BPB field reads at boot-sector offsets 11–90, FSInfo signatures `0x41615252`/`0x61417272`)
and any comparison against 32 GiB-class constants (sector counts near `0x4000000`, C_SIZE near
`0xFFFF`). Each finding would be recorded per `docs/reverse-engineering/EVIDENCE_STANDARD.md`.

## 8. Decision rules

* If **C and D pass** at a capacity under stock firmware → document FAT32 formatting procedure;
  **no firmware change** for that capacity (spec §8). Repeat under MC-107 (H7).
* If **B passes, C fails** → file-system or volume-size limit (H4/H6) → disassembly route (§7)
  to find the exact check; smallest possible patch (spec §9).
* If **B fails** → card-level reject (H1/H2) → disassembly of the driver's identification path.
* If **C mounts but D/verify shows aliasing** → stop all writes with that configuration; address
  arithmetic defect (H5); highest severity.

## 9. References

* Roland MC-101 specifications ("SD Card (SDHC supported)") — https://www.roland.com/us/products/mc-101/
* SD Association, capacity classes and default file systems — https://www.sdcard.org/developers/sd-standard-overview/capacity-sd-sdhc-sdxc-sduc/
* SD Association, Physical Layer Simplified Specification (CSD v2.0, §5.3.3; OCR/ACMD41; SDXC introduced in v3.01) — https://www.sdcard.org/downloads/pls/
* Microsoft, Maximum volume sizes (Windows 2000 FAT32: 32 GB format limit vs larger mount; 4,177,918-cluster driver limit) — https://learn.microsoft.com/en-us/previous-versions/windows/it-pro/windows-2000-server/cc938432(v=technet.10)
* Microsoft, FAT32 file system default cluster sizes and 32 GB format limit — https://learn.microsoft.com/en-us/previous-versions/aa364047(v=vs.85)
* Microsoft, exFAT file system specification — https://learn.microsoft.com/en-us/windows/win32/fileio/exfat-specification
* Microsoft, fatgen103 ("FAT: General Overview of On-Disk Format") — FAT type by cluster count, FAT size computation, FSInfo
* Roland, SP-404MK2 supported SD capacities by system version — https://support.roland.com/hc/en-us/articles/4408066121243
* RowdyVoyeur/mc101-rex `docs/system_architecture_and_boot_flow.md`, `docs/boot_rom_analysis.md`, `docs/core0_boot_and_memory_architecture.md` @ `721b088`
