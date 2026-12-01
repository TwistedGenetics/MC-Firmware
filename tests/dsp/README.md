# tests/dsp — audio/DSP regression (planned)

Storage changes must not degrade audio (spec §20). Plan, using Twisted Genetics DSP-Lab
(https://github.com/TwistedGenetics/DSP-Lab) for capture and analysis:

* Stock vs build-under-test null tests of identical projects (USB audio capture, sample-accurate alignment).
* Timing: MIDI clock jitter and note-on latency while the SD card is being read (sample browser,
  project load) — the storage path most likely to steal Core 0 time.
* Dropout detection during sustained SD activity (large directory scan, project save) at maximum polyphony.
* Pitch/sample-rate integrity of imported samples (sdcap test tones, FFT peak vs expected frequency).

Nothing is claimed about latency, bit-exactness or degradation until measured.
