# exFAT research (Phase 2 — not started)

Gated on Phase 1: only after FAT32 operation is proven at large capacities. Feasibility report
before any implementation (spec §11). Questions: can App1_Main's file-system layer be extended or
must it be replaced; code and RAM budget (Core 0 SDRAM is not mapped — TG-008); DMA/cache
coherency; reentrancy with the RTOS; impact on audio; recovery behaviour; licensing of any
implementation (e.g. FatFs licence terms; exFAT patent/licensing status to be checked at that time).

References: Microsoft exFAT specification; FatFs (elm-chan.org/fsw/ff/). `tools/sd-card-testing`
can already detect and describe exFAT volumes (`sdcap inspect`).
