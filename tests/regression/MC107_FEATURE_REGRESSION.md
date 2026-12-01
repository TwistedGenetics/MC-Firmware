# MC-107 Feature Regression Catalogue

Spec §5: all MC-107 functionality must remain available. This catalogue lists each feature, the
upstream evidence, and how this project will test it. **"Upstream status" is the upstream author's
claim (ROADMAP @ `7dbdc11`), not verified by this project.**

| # | Feature | Upstream status | Host-side test (this repo) | Hardware test |
|---|---|---|---|---|
| F01 | 8-track operation; SEL bank toggle (Bank A 1–4 / B 5–8) | HW-verified | pinned `.pat` hash + region validation (integration test) | HT-040 |
| F02 | Track fader banking (`FDR-ITCM-*`) | HW-verified (8-track) | same | HT-040 |
| F03 | MULTI knob banking C1–C4 (`KNOB-*`) | HW-verified (8-track) | same | HT-040 |
| F04 | SEL LEDs inverted for 5–8; fader RGB banking; drum-pad mute by bank | HW-verified (8-track) | same | HT-040 |
| F05 | External MIDI RX for tracks 5–8; SYSTEM(MIDI) Track Ch5..8 | HW-verified (8-track) | same | HT-040 (needs MIDI source) |
| F06 | 20-ch USB Vendor audio out, per-track stems 11–18 (MC-707 driver) | HW-verified | Core 1 DSP relocation records validated | HT-041 (DAW capture; DSP-Lab) |
| F07 | 8-track project load/save/import (`PRJ-*`) | HW-verified (8-track) | — | HT-040 |
| F08 | MC-707-depth Drum Pad Edit (11 sections, 147 params), WMT4 bug fixes | HW-verified | — | HT-042 |
| F09 | WMT1–4 per-layer WAV loading (`WMT1–4 WAVE`) | **pending** | — | HT-042 |
| F10 | WMT1–4 Sample Edit shortcuts; Sample Delete scans all layers | **pending** | — | HT-042 |
| F11 | SMPL CHOP: waveform, step/auto/manual slicing, audition, pad assign | **pending** | C source compiles for Cortex-M4 (CI); future: host unit tests of slicing/transient logic extracted from `sample_chop.c` | HT-043 |
| F12 | Button Navigation Mode | **pending** | C source compiles (CI) | HT-044 |
| F13 | RecSource / Scatter Position / DT1 Pos / Track Insert for TRK1–8 (Core 1 clamps) | **pending** | clamp WRITE records validated | HT-040 |
| F14 | `[MULTI FX]` USB mass storage (mc-101-boot) | HW-verified | — | HT-032 |
| F15 | Existing effects and synthesis unchanged | not separately claimed | — | HT-045 with DSP-Lab (null tests vs stock) |

HT-040…HT-045 will be written into `docs/engineering/HARDWARE_TEST_CHECKLIST.md` when the MC-107
baseline is installed (they require R4 approval). Automated host-side regression is limited to
what can be checked without the stock image: container structure, region map, patch-site set and
hashes (any change to the pinned `.pat` set fails CI).
