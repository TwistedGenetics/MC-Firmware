# Hardware Test Checklist — Product Owner

**Who runs these:** the product owner, on their own MC-101 (MC-707 tests come later, separately).
**Nothing here has been run yet.** Record results in `tests/hardware/results/` (one file per test
run, template at the end) and update `docs/engineering/ISSUE_REGISTER.md`.

Risk levels: **R0** no device involvement · **R1** stock device, read-mostly, expendable card ·
**R2** writes to expendable cards on the device · **R3** official firmware flash (stock) ·
**R4** experimental firmware flash — **requires written approval for that exact build**.

Tool used throughout: `python3 tools/sd-card-testing/sdcap.py` (Python 3.11+, no extra packages).
Raw-device commands (`inspect`, `locate`, `usage`) need the card **unmounted** and admin rights:
macOS `diskutil list` → `diskutil unmountDisk /dev/diskN` → use `/dev/rdiskN` with `sudo`;
Linux `/dev/sdX` or `/dev/mmcblkN` with `sudo`; Windows `\\.\PhysicalDriveN` as Administrator.
**Double-check the device number every time — reading the wrong disk is harmless, but formatting
the wrong disk (done by you with OS tools, never by sdcap) is not.**

---

## Equipment

* MC-101 on mains/USB power (not batteries) during any flash.
* Computer with an SD reader that is known to handle SDXC (test it with a card first).
* **Expendable** cards: one 32 GB SDHC (control), and SDXC cards of 64 GB, 128 GB, 256 GB —
  ideally two manufacturers per size. Buy from reputable sellers; counterfeits are common.
* The **recovery card** (≤32 GB SDHC, formatted on the MC-101, stock 1.82 files at root) — §HT-001.
* Headphones (WAV tone checks), phone camera (screens), stopwatch.

---

## HT-000 — Protect existing data · R0
1. Copy all projects/samples from the main card to the computer.
2. Make a full image of the main card; record its SHA-256; store two copies.
3. Put the main card away. **It is not used for any test below.**

**Pass:** image hash recorded, two copies exist.

## HT-001 — Record firmware and prepare the recovery card · R0
1. Power on, photograph the title screen (version).
2. Download MC-101 System Program 1.82 from Roland; record SHA-256 of the zip and the four
   `RPG69_*_up.bin` files (`shasum -a 256` / `certutil -hashfile <f> SHA256`).
3. Compare `RPG69_C0A_up.bin` with `ebdb8d987232a31972c881065254419187d586d73bb1c808e681b5dd278d8cf6`.
4. Format the 32 GB control card **on the MC-101** (SHIFT+FILTER → UTILITY → SD CARD FORMAT),
   copy the four stock files to its root, label it "MC-101 RECOVERY".

**Expected:** C0A hash matches. **If not:** stop and report — do not proceed to any MC-107 test.

## HT-002 — Prove the stock recovery path on this unit · R3 (official update)
*Optional but strongly recommended before any R4 test.* Re-flashing the same stock version is the
official Roland procedure; it proves the `[SHIFT]` path works on this unit with this card.
1. Power off, insert recovery card, hold `[SHIFT]`, power on. Follow prompts until complete.
2. Power-cycle; confirm Ver.1.82; confirm a project loads.

**Expected:** completes normally. **If it fails:** do not attempt anything else; contact Roland support.

## HT-010 — Qualify every test card on the computer · R0 (card only)
For each expendable card, **before it goes anywhere near the MC-101**:
1. Format it as FAT32 full-size (procedure: `research/fat32/LARGE_FAT32_FORMATTING.md`).
2. `sdcap inspect <raw-device> > card-<id>-inspect.txt` — record vendor, size, layout.
3. Mount it; `sdcap fill <mount>` (fills the whole card; takes hours on large cards).
4. Eject, re-insert; `sdcap verify <mount>` → must print `"result": "PASS"`.
5. Delete `TGSDTEST/`.

**Expected:** PASS with 0 bad blocks. **Any `aliased` blocks ⇒ counterfeit/faulty card: discard it.**

---

## Stock firmware matrix (HT-020 … HT-028)
Layouts (from the root cause report §6): **A** factory exFAT · **B** one 30 GiB FAT32 partition at
the start · **C** full-size FAT32, 32 KiB clusters · **Control** 32 GB SDHC formatted on the MC-101.
Re-create layouts with OS tools (see `research/fat32/LARGE_FAT32_FORMATTING.md`); always record
`sdcap inspect` output for the exact card state tested.

## HT-020 — Recognition · R1
For each card × layout (Control, A, B, C):
1. Power off, insert, power on; time from power-on to the normal screen (stopwatch).
2. Open the sample browser (any WAV import screen) — does the card's content list?
3. Note any message ("SD card not formatted", "SD card error", etc.) — photograph it.
4. If the device shows free space anywhere, note it; compare with the computer's figure.

**Record:** recognised Y/N, message, boot time, free space shown. **No writes in this test.**
**Interpretation:** B fails ⇒ card-level rejection (H1/H2). A fails but C works ⇒ file system (H3).

## HT-021 — Read beyond 32 GiB · R1
Layout C only, on a card that passed HT-020.
1. On the computer: `sdcap fill <mount> --until-used-gib 33` (pushes free space past 32 GiB).
2. `sdcap wavs <mount>/TGWAV --count 13 --run-id <date>` (13 tones, one semitone apart, 220–440 Hz).
   If the MC-101's WAV browser only lists a particular folder (check the owner's manual / where
   your existing WAVs live), generate into that folder instead and use that path below.
3. Unmount; `sdcap locate <raw> TGWAV/TGT00000.WAV TGWAV/TGT00012.WAV` → must say
   **ENTIRELY BEYOND boundary**. Record output.
4. On the MC-101: import `TGT00000.WAV` and `TGT00012.WAV` to two pads; audition.

**Expected:** both load; TGT00012 (440 Hz) sounds exactly one octave above TGT00000 (220 Hz).
Wrong pitch, noise, silence or a load error ⇒ fail.

## HT-022 — Write beyond 32 GiB, reload, power-cycle · R2
Layout C after HT-021 (free space starts beyond 32 GiB).
1. Computer: `sdcap snapshot <mount> before.json`.
2. MC-101: create a new project using an imported WAV from HT-021; **save** it; note its name.
3. Power off/on ×3; reload the project each time; play it.
4. Computer: `sdcap snapshot <mount> after.json`; `sdcap compare before.json after.json --allow ROLAND/`
   → must report no unexpected changes outside the project folder(s).
5. Unmount; `sdcap locate <raw> <path-of-saved-project-files>` → record where they landed.
6. Mount; `sdcap verify <mount>` → the filler data must still PASS.

**Expected:** project reloads identically; saved files located beyond 32 GiB; filler PASS; no
unexpected changes. **Aliased blocks or changed filler ⇒ stop all writes on large cards; report
immediately (H5, highest severity).**

## HT-023 — Near the end of the partition · R2
1. Computer: `sdcap fill <mount>` until "volume-full", then delete the last 2 `TG*.BIN` files
   (frees ≈2 GiB at the end of the volume).
2. Repeat HT-022 steps 2–6. `locate` should show the saved files near the end of the volume.

## HT-024 — 64 KiB-cluster discriminator · R2 (128 GB and 256 GB only)
Re-format a 128 GB card as full-size FAT32 with **64 KiB** clusters; repeat HT-020 and HT-022.
Only meaningful if 32 KiB layouts failed at that size — tells cluster-count caps from size caps.

## HT-025 — Full volume and fragmentation · R2
1. Fill the card completely with `sdcap fill`. On the MC-101 try to save a project.
   **Expected:** clear "full" error, no crash; filler still PASSes afterwards.
2. Delete every second `TG*.BIN` (fragmented free space); save and reload a project; filler PASS.

## HT-026 — USB storage mode, full capacity · R1/R2
1. Hold `[PROJECT]`, power on (stock Storage mode); connect USB.
2. Does the computer see the full capacity? Record the size it reports.
3. Through the MC-101: `sdcap verify <mount>` on the filler data (reads across the whole card).
4. Through the MC-101: `sdcap fill <mount> --max-gib 2` then `sdcap verify` (writes via USB).

**Expected:** full size reported; PASS for both.

## HT-027 — The MC-101's own SD CARD FORMAT on a >32 GB card · R2 (expendable card)
1. Format a 64 GB card on the MC-101.
2. Computer: `sdcap inspect <raw>` — record partition, file system, cluster size, **volume size
   vs card size** (does it use the whole card?).

## HT-028 — Repeated insertion / power cycles · R1
10 × (power off, remove card, insert, power on, load project) on the best-performing large card.
Then `sdcap verify` → PASS.

---

## MC-107 baseline (HT-030 … HT-032) — **R4: requires written approval**
Approval must name: upstream commit `7dbdc11`, the `RPG69_C0A_up.bin` produced by the upstream
patcher (its SHA-256 must be `aecbabfa926321d48d0421b74d78acdb970c598e1e0139e5f1128a7ed7592565`),
and the `.pat` hashes in `third_party/edco-mc-107.lock.json`. HT-002 must have passed.

## HT-030 — MC-107 boot from control card, then from large cards · R4
1. Install MC-107 per upstream Quick Start **using the 32 GB control card**; confirm 8-track mode.
2. Copy `/firmware/` (firmware.ini + .pat) to each large card that passed HT-020 layout C.
3. Boot from each. **Expected:** MC-107 features present (8 tracks). If the unit boots stock
   behaviour or hangs, mc-101-boot cannot read that card (H7) — power off; boot again with the
   control card to confirm the unit is fine.

## HT-031 — MC-107 beyond-boundary write/read · R4
Repeat HT-021 and HT-022 under MC-107.

## HT-032 — `[MULTI FX]` USB mass storage · R4
Repeat HT-026 using `[MULTI FX]` at power-on (mc-101-boot's own MSC).

## HT-050 — Recovery drill: back to stock · R3
Follow `docs/recovery/STOCK_FIRMWARE_RECOVERY.md` §4.1. **Expected:** Ver.1.82, stock behaviour.

---

## Result record template (`tests/hardware/results/YYYY-MM-DD_HT-0xx.md`)

```
Test: HT-0xx            Date:            Tester:
Device: MC-101 serial (last 4 only):     Firmware shown at boot:
Build under test: stock 1.82 | MC-107 7dbdc11 | TG <commit>   (+ SHA-256 of files on card)
Card: brand / model / capacity / purchase source / card id
Card layout: attach `sdcap inspect` output
Steps followed exactly? Y/N (deviations:)
Observations: (photos attached)
sdcap outputs attached: fill / verify / locate / snapshot-compare
Result: PASS / FAIL / INCONCLUSIVE
Recovery needed? Y/N (what was done)
```
