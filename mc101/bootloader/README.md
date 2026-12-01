# mc101/bootloader

The MC-101 currently boots patches through Ed Coffey's **mc-101-boot** (installed by flashing a
modified `RPG69_C0A_up.bin` produced by the upstream web patcher). Its source is **not public**
(TG-001), so this directory holds no code. Twisted Genetics will not write its own bootloader
unless (a) mc-101-boot source cannot be obtained and (b) the product owner approves the scope,
because a bootloader is the highest-risk component in the chain.

What we know about mc-101-boot (all upstream-claimed): SD card FAT reader; `/firmware/firmware.ini`
parser; MC1P v2 applier (two-pass verify-then-apply in the Python reference); Core 1 staging at
`0x61600000` via `c1a_stub`; `[MULTI FX]` USB mass storage. Its SD stack is "S2" in the SD
root-cause report.
