# Stock Firmware Recovery — Requirements and Known Limits (MC-101)

> **Status: NOTHING IN THIS DOCUMENT HAS BEEN VERIFIED ON THE PRODUCT OWNER'S HARDWARE.**
> It records what Roland documents, what upstream claims and what reverse-engineering documents
> describe, each labelled. No recovery procedure here is guaranteed. Spec §16.

## 1. Rules

1. No experimental firmware is installed without the product owner's explicit, written approval
   for that specific build (commit + SHA-256 of every file placed on the card).
2. **Never write SPI flash sector 0** (App0 / `BMC 0.10` / `App0_UPD` / individual calibration
   data). No tool in this project does so, and no procedure may ask for it. Sector 0 is what makes
   recovery possible (§3). [mc101-rex: "A single mistake in writing to SPI Flash Sector 0 risks
   hard-bricking the device with zero fallback."]
3. **Never** use the `[EXIT]`-at-power-on Sub-CPU update mode unless Roland instructs it.
4. **Never** put any MC-101 file on an MC-707, or the reverse.
5. Power during any `[SHIFT]` update: mains/USB power from a reliable source, not low batteries.
   Roland's own update instructions warn that a power failure during an update can leave the unit
   unable to start normally and require service (stated for the MC-707 on Roland's update pages;
   assume the same for the MC-101).

## 2. What to obtain and record before anything else (HT-000/HT-001)

| Item | Where | Record |
|---|---|---|
| MC-101 System Program **Ver.1.82** (`mc101_sys_v182.zip`) | https://www.roland.com/global/support/ → MC-101 → Updates & Drivers | download date, URL, SHA-256 of the zip and of all four `RPG69_*_up.bin` files |
| Currently installed version | shown on the title screen at power-on | photo |
| Full image of the product owner's **existing** SD card | computer: `dd`/Disk Utility "Image"/Win32 Disk Imager | image SHA-256; keep two copies; then put that card away — it is **never** used for testing |
| Dedicated **recovery card** | a known-good **≤32 GB SDHC** card, formatted **on the MC-101**, labelled "MC-101 RECOVERY" | contains only the four stock 1.82 files at the root |
| Owner's manual section on updating | Roland support site | link |

Expected `RPG69_C0A_up.bin` (v1.82) SHA-256, **as asserted by the upstream xorpatch header (not yet
independently verified)**: `ebdb8d987232a31972c881065254419187d586d73bb1c808e681b5dd278d8cf6`,
3,499,600 bytes. If the product owner's download does not match, **stop** — the upstream patcher
would refuse it anyway, and our target definition would be wrong.

## 3. Boot chain and why recovery is expected to work *(upstream-claimed / RE-documented)*

* The boot ROM loads **App0** from flash sector 0. App0 scans the front-panel buttons; with
  `[SHIFT]` held it runs Roland's **SD update loader** (`= UPDATE =`) *without* loading App1_Main.
  [mc101-rex `docs/boot_rom_analysis.md` §3.4]
* MC-107 is installed by flashing a modified `RPG69_C0A_up.bin` (App1_Main container with
  mc-101-boot appended). It does **not** touch sector 0, and leaves `RPG69_C1A` stock.
  [upstream README Quick Start]
* Therefore a broken App1_Main/mc-101-boot should still allow `[SHIFT]` update mode, from which
  the **stock** `RPG69_C0A_up.bin` can be re-flashed. Upstream: "You can revert to stock v1.82 at
  any time by flashing only the unmodified stock `RPG69_C0A_up.bin` using the standard `[SHIFT]`
  + power-on firmware update method."

What would break this assumption (none observed, none excluded):

| Failure | Consequence | Mitigation |
|---|---|---|
| Power loss **during** a `[SHIFT]` flash of C0A | C0A partition partially written. App0 should still offer `[SHIFT]` mode, but Roland's guidance says such failures may need service. | Reliable power; never interrupt; verify files before starting |
| App0's SD driver cannot read the recovery card | Cannot load the update file | Recovery card is ≤32 GB SDHC FAT32, formatted on the MC-101; keep two |
| A future project patch modifies sector 0 | Recovery path destroyed | Forbidden by rule 1.2; patcher must refuse such targets |
| C1A modified (e.g. for a boot-ROM dump) | Core 1 runs modified code | Re-flash stock `RPG69_C1A_up.bin` the same way (unencrypted container; upstream-claimed safe) |

## 4. Recovery procedures (to be verified — HT-002 and HT-050)

### 4.1 Return from MC-107 to stock 1.82 *(upstream-documented; unverified here)*
1. Power off. Insert the **recovery card** (stock 1.82 files at root).
2. Hold `[SHIFT]`, power on; keep holding until `= UPDATE =` / progress appears.
3. Let the update finish completely; follow on-screen prompts; power-cycle when told.
4. Confirm the title screen shows Ver.1.82 and that MC-107-only features (8 tracks, SEL bank
   toggle, extra menu items) are gone.
5. Remove `/firmware/` from any card that will be used with stock firmware, to avoid confusion.

Whether flashing **only** `RPG69_C0A_up.bin` is sufficient (upstream says yes) or all four files
should be flashed is to be confirmed in HT-050; if in doubt, the full stock set is the
conservative choice.

### 4.2 Non-flashing fallbacks under MC-107 *(answered from source; unverified on hardware)*
Answers come from mc-101-boot source @ `69bf1f0` (`docs/audits/MC101_BOOTLOADER_SOURCE_AUDIT.md`
§3). The distributed bootloader very probably matches that source, but this is not byte-proven
(TG-001). Hardware confirmation: HT-033 and HT-034.

| Situation | Behaviour from source | Fallback |
|---|---|---|
| `/firmware/firmware.ini` removed or renamed (or missing, unreadable, > 4,096 bytes, not UTF-8) | Starts **stock App1_Main, unpatched**, with no message (`main.rs` L67, L233-234, L335) | **Yes: a no-flash fallback to stock behaviour.** Confirm with HT-034 after HT-002 has proven §4.1 |
| No card, unreadable card, exFAT, GPT, unsupported partition type | Same: stock, unpatched, no message (L228-231, L335) | Yes |
| A listed `.pat` missing, too large, CRC or framing failure, or a WRITE whose expected CRC mismatches | **Halts** with an LCD message; nothing is applied (verify-then-apply, L254-256, L319-321, L431-458, L636) | Power off, remove the card, fix or remove `/firmware/` on a computer |
| Partition typed FAT but holding a non-FAT boot sector; corrupt directory loop | **Halts** ("FAULT: PANIC") or hangs (TG-025) | Power off, remove the card |
| `[MULTI FX]` held at power-on | mc-101-boot's USB Mass Storage mode; App1_Main does not start (L216-218, L844-884) | Edit the card from a computer without removing it |

mc-101-boot contains no flash program or erase routine (source search for QSPI programming found
only base-address constants), so none of these situations changes flash. Caveat: a `.pat` may
write any address, including MMIO (TG-007), so this holds only for patches that pass
`mc1p_check.py`. The §4.1 `[SHIFT]` path (Roland App0) is independent of all of these.

## 5. Recovery limitations (current knowledge)

* No JTAG/SWD access is documented for the MC-101; no low-level recovery exists in this project.
* App0 and the SD updater are Roland code; their card compatibility is unknown beyond the
  documented SDHC support. The mc-101-boot source says nothing about App0 (stack S1).
* Sub-CPU firmware is out of scope; never update it.
* The MC-707 has a different update container (`MC707_UPA_up.bin`) and none of this applies to it.

## 6. Data backup rules

* Image the product owner's main card before any test (§2) and verify the image hash.
* Projects and sample libraries are copied to a computer before *any* firmware change, even stock
  re-flashes.
* Destructive tests use expendable cards only, with disposable test data generated by
  `tools/sd-card-testing/sdcap.py`.
