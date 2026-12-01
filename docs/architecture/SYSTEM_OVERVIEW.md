# MC-101 System Overview (as currently understood)

Every statement carries a source and status. Nothing here is verified on the product owner's
hardware yet. Primary sources: RowdyVoyeur/mc101-rex docs @ `721b088` (RE), edco/mc-107 @
`7dbdc11` (upstream), Roland documentation.

## Processors and memory *(mc101-rex — upstream-claimed)*

| Item | Value |
|---|---|
| SoC | Roland "BMC (ESC2)", dual ARM Cortex-M4 r0p1 (CPUID `0x410FC241`) |
| Core 0 | μT-Kernel/TOPPERS RTOS; UI, display, sequencer, **SD storage**, USB, MIDI |
| Core 1 | bare-metal Zen-Core synthesis/DSP, voice allocation, effects, audio DMA |
| ITCM | Core 0: 512 KiB @ `0x01000000`; Core 1: 256 KiB @ `0x01100000` |
| SRAM | ≥768 KiB @ `0x20000000` (audio buffers, Core 1 data/stack) |
| SDRAM | 32 MiB @ `0x60000000–0x61FFFFFF`, shared; Core 0 image @ `0x60000000`, Core 1 image @ `0x61000000` |
| Flash | QSPI NOR, 48 MB total (32 MB + 16 MB) |
| IPC | mailbox @ `0x01140000` |

Full region table with roles and evidence status: `mc101/targets/mc101-v1.82.json`.

## Firmware containers *(mc101-rex, upstream)*

| File | Contents | Encrypted |
|---|---|---|
| `RPG69_C0A_up.bin` | Core 0 App1_Main (3,499,600 B container) | yes (DES/3DES) |
| `RPG69_C0C_up.bin` | Core 0 content: tones, kits, init project | no (Roland QSPI FS) |
| `RPG69_C1A_up.bin` | Core 1 `idm1.bin` (ITCM) + `sdram1.bin` (SDRAM) | no |
| `RPG69_C1C_up.bin` | Core 1 wavetables, synthesis frameworks | no |

## Boot chain with MC-107 installed

```
Boot ROM → App0 (flash sector 0; stock; never modified)
   ├─ [SHIFT]  → Roland SD update loader ............................ SD stack S1
   ├─ [EXIT]   → Sub-CPU update (never use)
   └─ normal   → C0A container (stock ciphertext + hook + mc-101-boot)
                  mc-101-boot (source: edco/mc-101-re @69bf1f0) ...... SD stack S2
                    ├─ card/FS/ini unusable → stock App1_Main, unpatched (silent)
                    ├─ [MULTI FX] → USB mass storage (mc-101-boot)
                    ├─ /firmware/firmware.ini → mc107-0.pat (Core 0), mc107-1.pat (Core 1, staged @0x61600000)
                    └─ App1_Main (patched in SDRAM) ................... SD stack S3
                         └─ [PROJECT] at power-on → stock USB Storage mode
```

## SD subsystem *(this project's analysis: `docs/architecture/MC101_STORAGE_ARCHITECTURE.md`, `research/sd-card/`)*

* SD host controller: a **TMIO/SDHI-family register layout** at `0x4000_5000`, companion DMA FIFO
  `0x4000_3000` on DMAC0 channel 3 (mc-101-boot source; every register offset is 2× the Linux
  `tmio_mmc` offset). **No manufacturer or model claimed**; version register unread.
* Three independent SD stacks (S1 App0, S2 mc-101-boot, S3 App1_Main), one controller. Each needs
  its own capacity qualification.
  - S2 source is public (`edco/mc-101-re` @ `69bf1f0`): no capacity limit up to 2 TB; MBR +
    FAT16/FAT32 only; an unreadable card gives a silent stock boot.
  - S1 and S3 are Roland code; unknown. S3 lead: CSD decode at App1 ITCM `0x0100_4DB0` (TG-028).
* Roland specification: "SD Card (SDHC supported)".

## What is not known (and blocks later phases)

* Roland's own SD driver and FAT implementation (S1, S3) (Phase 1, TG-012/TG-016/TG-028).
* Allocator / BSS bounds in SDRAM (TG-008), upper-SDRAM ownership (TG-010), sample memory format
  and size (TG-011) — Phase 3/4.
* MC-707 architecture (Phase 5, TG-019).
