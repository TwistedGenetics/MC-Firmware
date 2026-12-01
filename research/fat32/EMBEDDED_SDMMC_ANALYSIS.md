# embedded-sdmmc 0.10.0: FAT Layer of mc-101-boot (Stack S2)

| | |
|---|---|
| **Version used** | `embedded-sdmmc 0.10.0` (released 2026-07-24), `embedded-sdmmc-types 0.1.0`. Source: mc-101-boot `Cargo.lock` L347-362, checksum `3fc3ac32bcb461732f1cbc1f199ae3c09f150b18ac6f48a560bef91e0d73ca30` |
| **Source reviewed** | https://github.com/rust-embedded-community/embedded-sdmmc-rs, tag `v0.10.0`, commit `10edd5a9d4c5ce6a9a4a474c9893fbda0d8fcf2a`. The tag's dependency list matches the lock file. **Not verified:** that the crates.io `.crate` (the checksum above) is byte-identical to the tag. Doing so needs crates.io access, which this environment does not have. |
| **Compared with** | `develop` @ `32e7ece` (2026-11-06): 20 commits after the tag, unreleased |
| **Licence** | MIT OR Apache-2.0 (NOTICE: Jonathan Pallant & Rust Embedded Community; Bill Greiman 2011-2018) |
| **How mc-101-boot uses it** | `VolumeManager<SdRef, BootTimeSource, 4, 4, 1>`. Opens `VolumeIdx(0)`. **Read-only** (`Mode::ReadOnly`), and only to read `firmware.ini` and the `.pat` files (`core0/src/fs.rs` L74-161) |
| **Author / date** | Claude Code, 2026-12-01; not independently reviewed |

Paths below are relative to `embedded-sdmmc/src/` at `v0.10.0`.

## 1. Answers to the directive's questions

| Topic | Finding | Lines |
|---|---|---|
| **Partition handling** | MBR only. The `0x55AA` signature is required. The four primary entries are selected by index; there is no extended/logical partition support. Status byte must be `0x00` or `0x80`. **GPT is explicitly unsupported.** | `volume_mgr.rs` L100-216 (GPT comment L102-103, L159-163) |
| **Partition types** | Accepted: `0x04`, `0x06`, `0x0E` (FAT16), `0x0B`, `0x0C` (FAT32). Anything else, including `0x07` (exFAT/NTFS) and `0xEE` (GPT protective), → `FormatError("Partition type not supported")` | `lib.rs` L538-549; `volume_mgr.rs` L197-214 |
| **No partition table** | A boot sector at LBA 0 ("superfloppy") is read as an MBR. Its partition bytes are boot code, so this normally fails the status/type checks → error | `volume_mgr.rs` L164-184 |
| **FAT type** | By cluster count (fatgen103): < 4085 → FAT12 **unsupported**; < 65525 → FAT16; otherwise FAT32. FAT32 also requires `BPB_FSVer == 0` | `fat/bpb.rs` L33-55 |
| **exFAT** | **Not supported** (no code path) | — |
| **Max volume / sector limits** | `BlockIdx` and `BlockCount` are `u32` (`embedded-sdmmc-types blockdevice.rs` L95, L143). Absolute LBAs must be < 2³², i.e. the volume must end below **2 TiB**. No other size cap. | — |
| **Cluster count limits** | `cluster_count: u32` computed from the BPB; no upper cap beyond `u32`. Entries are masked to 28 bits. `next_cluster` panics only for cluster numbers above `u32::MAX/4` (unreachable with 28-bit entries) | `fat/bpb.rs` L39; `fat/volume.rs` L299-303, L334-336 |
| **32-bit overflow** | Block arithmetic uses plain `+`/`-`, which wraps silently in release builds (`blockdevice.rs` L112-170). For valid FAT32 volumes below 2 TiB nothing overflows: the largest product, `(cluster − 2) × blocks_per_cluster`, is at most the volume's sector count. Corrupt BPB/FAT values can overflow (§3) | `fat/volume.rs` L380-389 |
| **FAT traversal** | `next_cluster` reads one FAT sector per step through a **single-block cache**. It returns the next cluster without checking it against `cluster_count`. Directory iteration has **no loop guard**: a looped directory chain would hang. File reads stop at the file length | `fat/volume.rs` L293-353, L747-786; `lib.rs` L331-335 |
| **Mount cost** | Reads the BPB and FSInfo only. **No FAT scan at mount**, so mount time does not grow with card size. The free-cluster count comes from FSInfo (trusted) | `fat/volume.rs` L1400-1487 |
| **Directory handling** | Directories are walked sector by sector. No size cap beyond the FAT32 chain. Up to `MAX_DIRS`=4 open (mc-101-boot setting) | `fat/volume.rs` L747-786 |
| **Long filenames** | Reading: `iterate_dir_lfn` with a caller buffer (mc-101-boot passes **128 bytes**: `fs.rs` L169). Overflow is detected (`LfnBuffer.overflow`). Creating LFN entries: not supported (8.3 only). mc-101-boot opens by 8.3 name first and falls back to LFN matching | `filesystem/filename.rs` L225-262; `fs.rs` L127-147, L164-185 |
| **File size** | `u32` sizes and offsets (FAT limit 4 GiB − 1) | `filesystem/directory.rs` L27; `filesystem/files.rs` L325 |
| **Read / write** | Both implemented. Write allocation has a past-end-of-volume defect (§2). mc-101-boot does not write. | `fat/volume.rs` L1089-1240 |
| **Memory** | One 512-byte block cache per `VolumeManager`; fixed tables sized by const generics (4 dirs, 4 files, 1 volume); no heap | `lib.rs` L331-335; `volume_mgr.rs` L33-41 |

## 2. Confirmed defect in the write path (fixed upstream after 0.10.0)

**E-01: Writing near the end of a volume can allocate clusters past the end of the volume.**
- `find_next_free_cluster` (FAT32 arm, `fat/volume.rs` L1128-1158) checks `current_cluster < end_cluster` only once per FAT **sector**. Its inner loop walks all 128 entries of that sector.
- The last FAT sector normally contains padding entries beyond the last cluster, and these are zero. So it can return a cluster number ≥ `cluster_count + 2`.
- `alloc_cluster` (L1164-1196) uses that result without checking it and links it into the file.

Consequence:
- File data is written to sectors beyond the volume's data region, extending past the volume end.
- This happens not only on a full volume. It also happens when the next-free hint is near the end and free clusters exist earlier: the search returns the padding entry instead of wrapping.

Evidence:
- **Source reading.**
- **Transcribed test:** `tests/rust/bootloader_capacity.rs` `v0_10_allocates_past_end_of_full_volume` and `v0_10_allocates_past_end_even_when_space_is_free_at_the_start`, on a 64 GB geometry. The returned cluster starts after the data region and its sectors extend past the volume end. The fixed search returns "disk full", or wraps to cluster 2.
- **Upstream:** fixed in `develop` commit `03adea3` (2026-10-05, PR #255, "Keep the free cluster search inside the volume"). Its message reports the same effect: on their test disk the data landed "over the boot sector of the next partition".
- Related unreleased fixes: `91c9047` (last free cluster unusable), `af81658` (free-count underflow), and truncate/delete fixes. See the develop CHANGELOG "Unreleased".

Impact here:
- **None for mc-101-boot** (read-only).
- Latent in `mc-1r1` (`fs.rs` `write_root_file`, not called at this commit).
- Disqualifies 0.10.0 for any Twisted Genetics feature that writes to the card. This is exactly the "near the end of the partition" case the spec requires us to test (§10).

## 3. Robustness issues relevant to mc-101-boot's read-only use

| ID | Issue | Lines | Effect on MC-107 boot |
|---|---|---|---|
| E-02 | `total_blocks − non_data_blocks` with no underflow check; division by `blocks_per_cluster` with no zero check | `fat/bpb.rs` L35-39 | A FAT-typed partition holding a non-FAT (e.g. exFAT) boot sector → divide-by-zero **panic** → mc-101-boot "FAULT: PANIC" halt (audit B-25). Remove the card to recover. |
| E-03 | FAT32 path does not check `bytes_per_block == 512` (FAT16 path does) | `fat/volume.rs` L1419-1422 vs L1449 | Non-512-byte logical sectors mis-parsed. Not seen on SD cards |
| E-04 | No check that BPB TotSec fits inside the MBR partition or the device; `num_blocks` stored, unused | `fat/volume.rs` L1403-1467 | Reads follow the FAT; a malformed volume could direct reads past the partition. Read-only: no damage |
| E-05 | `next_cluster` returns unchecked cluster numbers; `cluster_to_block` multiplies in `u32` | `fat/volume.rs` L334-350, L380-389 | A corrupt chain can make reads come from wrong sectors. `.pat` CRC catches wrong data; `firmware.ini` garbage is tolerated by the parser |
| E-06 | Directory chain loop → infinite iteration | `fat/volume.rs` L764-785 | A corrupted directory could hang the boot. Remove the card to recover |
| E-07 | FSInfo free count trusted; `free_clusters_count -= 1` can underflow | `fat/volume.rs` L1218-1221 | Write path only |

## 4. Practical restrictions by capacity (S2 only)

Assumes MBR, single partition type `0x0C`, FAT32, 32 KiB clusters, `BPB_FSVer` 0. Cluster counts
from `sdcap geometry`.

| Card | Clusters | Absolute LBA range | embedded-sdmmc 0.10.0 (read-only) | Notes |
|---|---|---|---|---|
| 64 GB | 1,952,519 | < 2³² | **no restriction found** | — |
| 128 GB | 3,905,167 | < 2³² | **no restriction found** | — |
| 256 GB | 7,810,464 | < 2³² | **no restriction found** | — |
| 512 GB | 15,621,057 | < 2³² | **no restriction found** | — |
| 1 TB | 30,509,999 | < 2³² | **no restriction found** | Mount reads BPB + FSInfo only; path walk reads a few directory sectors. No size-dependent cost was identified. |
| 2 TB | 61,020,128 | < 2³² | no restriction found | A card of exactly 2 TiB (theoretical) would put its last sector at LBA 2³²−1, the edge of `u32` |
| any | — | — | **exFAT / GPT / type 0x07 / superfloppy → stock boot, no patches** | The formatting procedure must produce MBR + type 0x0C |

**Conclusion:** at source level, nothing in embedded-sdmmc 0.10.0 restricts *reading* FAT32 SDXC
volumes from 64 GB to 1 TB. For any **writing** use it is disqualified (E-01) until upgraded past
`03adea3`. None of this is hardware-validated (HT-030/031).

## 5. References

- embedded-sdmmc-rs, tag `v0.10.0`: https://github.com/rust-embedded-community/embedded-sdmmc-rs/tree/v0.10.0
- Fix commit `03adea3` and the develop CHANGELOG "Unreleased" section (same repository)
- Microsoft fatgen103 (FAT type determination, FSInfo)
