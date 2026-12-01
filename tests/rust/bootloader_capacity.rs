// Copyright 2026 Twisted Genetics
//
// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.
//
// Capacity-arithmetic regression tests for the mc-101-boot SD/MSC path and
// the embedded-sdmmc 0.10.0 cluster allocator.
//
// Build & run (no dependencies, any host with rustc >= 1.70):
//     rustc --edition 2021 --test tests/rust/bootloader_capacity.rs -o /tmp/bootcap && /tmp/bootcap
//
// Provenance of transcribed code (kept minimal, expressions copied verbatim,
// register reads replaced by function arguments):
//   * edco/mc-101-re @ 69bf1f0797e69bafe645642e071059c2e1dc710d (MPL-2.0, Ed Coffey)
//       mc-101-boot/core0/src/sd.rs   L491-519 decode_csd_blocks, L565 DMA burst count,
//                                     L643 SDSC/SDHC addressing, L964-968 num_blocks
//       mc-101-boot/core0/src/msc.rs  L476-538 READ CAPACITY(10)/(16), READ FORMAT CAPACITIES,
//                                     L561-586 READ(10) LBA advance
//       mc-101-boot/core0/src/main.rs L851 storage-mode MB display
//   * rust-embedded-community/embedded-sdmmc-rs v0.10.0 (MIT OR Apache-2.0,
//     Copyright (c) 2018-2024 Jonathan 'theJPster' Pallant and the Rust Embedded
//     Community developers; Copyright (c) 2011-2018 Bill Greiman)
//       embedded-sdmmc/src/fat/volume.rs L1089-1162 find_next_free_cluster (FAT32 arm),
//                                        L1164-1196 alloc_cluster (search part only),
//                                        L367-391 cluster_to_block (FAT32 arm)
//     and the fixed search from develop commit 03adea3 ("Keep the free cluster
//     search inside the volume", 2026-10-05).
//
// These tests exercise the ARITHMETIC, transcribed and run on a host. They
// are not a substitute for running the real firmware on a real card.

#![allow(dead_code)]

// ---------------------------------------------------------------------------
// Transcriptions (upstream semantics; do not "fix" here — tests document them)
// ---------------------------------------------------------------------------

/// sd.rs L491-519: decode SDHI R2 response words (CSD bits [127:8] >> 8).
fn upstream_decode_csd_blocks(r0: u32, r1: u32, r2: u32, r3: u32) -> u64 {
    let csd_ver = (r3 >> 22) & 0x3;
    if csd_ver == 1 {
        let c_size = ((r1 >> 8) & 0x003F_FFFF) as u64;
        (c_size + 1) * 1024
    } else {
        let _ = r0;
        let read_bl_len = (r2 >> 8) & 0xF;
        let c_size = (((r2 & 0x3) << 10) | ((r1 >> 22) & 0x3FF)) as u64;
        let c_size_mult = ((r1 >> 7) & 0x7) as u32;
        let mult = 1u64 << (c_size_mult + 2);
        let block_len = 1u64 << read_bl_len;
        ((c_size + 1) * mult * block_len) / 512
    }
}

/// sd.rs L964-968: embedded_sdmmc::BlockDevice::num_blocks (saturating u64 -> u32).
fn upstream_num_blocks(block_count: u64) -> u32 {
    block_count.min(u32::MAX as u64) as u32
}

/// sd.rs L643 (and L702, L785, L875, L986, L1035): command argument.
fn upstream_sd_addr(is_sdhc: bool, lba: u32) -> u32 {
    if is_sdhc { lba } else { lba.wrapping_mul(512) }
}

/// sd.rs L565: DMAC0 CH3 32-byte burst count field.
fn upstream_dma_bursts(byte_len: usize) -> u32 {
    ((byte_len >> 5) - 1) as u32 & 0xFFFF
}

/// msc.rs L476-489: READ CAPACITY(10) -> (last_lba, block_len); None => NOT READY.
fn upstream_read_capacity10(blocks: u64) -> Option<(u32, u32)> {
    if blocks == 0 {
        return None;
    }
    let last_lba = (blocks - 1).min(u32::MAX as u64) as u32;
    Some((last_lba, 512))
}

/// msc.rs L506-518: READ CAPACITY(16).
fn upstream_read_capacity16(blocks: u64) -> Option<(u64, u32)> {
    if blocks == 0 {
        return None;
    }
    Some((blocks - 1, 512))
}

/// msc.rs L527: READ FORMAT CAPACITIES number of blocks.
fn upstream_read_format_capacities(blocks: u64) -> u32 {
    blocks.min(u32::MAX as u64) as u32
}

/// main.rs L851: storage-mode MB shown on the LCD.
fn upstream_storage_mode_mb(block_count: u64) -> u32 {
    (block_count / 2048) as u32
}

// ---------------------------------------------------------------------------
// Independent reference model (written from the SD Physical Layer spec, not
// from the upstream code)
// ---------------------------------------------------------------------------

const KIB: u64 = 1024;
const GIB: u64 = 1 << 30;
const GB: u64 = 1_000_000_000;

/// Build a 128-bit CSD v2.0 register (CSD_STRUCTURE=1, READ_BL_LEN=9, C_SIZE[69:48]).
fn csd_v2(c_size: u32) -> u128 {
    assert!(c_size <= 0x3F_FFFF, "C_SIZE is a 22-bit field");
    (1u128 << 126) | (9u128 << 80) | ((c_size as u128) << 48)
}

/// Build a CSD v1.0 register (READ_BL_LEN[83:80], C_SIZE[73:62], C_SIZE_MULT[49:47]).
fn csd_v1(read_bl_len: u32, c_size: u32, c_size_mult: u32) -> u128 {
    ((read_bl_len as u128) << 80) | ((c_size as u128) << 62) | ((c_size_mult as u128) << 47)
}

fn with_structure(csd: u128, structure: u32) -> u128 {
    (csd & !(3u128 << 126)) | ((structure as u128) << 126)
}

/// SDHI/TMIO response registers hold CSD bits [127:8] shifted down 8 bits.
fn sdhi_words(csd: u128) -> (u32, u32, u32, u32) {
    let v = csd >> 8;
    (v as u32, (v >> 32) as u32, (v >> 64) as u32, (v >> 96) as u32)
}

fn decode(csd: u128) -> u64 {
    let (r0, r1, r2, r3) = sdhi_words(csd);
    upstream_decode_csd_blocks(r0, r1, r2, r3)
}

/// What a real card of `bytes` nominal capacity would report: the largest
/// C_SIZE with (C_SIZE+1) * 512 KiB <= bytes.
fn c_size_for(bytes: u64) -> u32 {
    (bytes / (512 * KIB) - 1) as u32
}

fn spec_blocks_v2(c_size: u32) -> u64 {
    (c_size as u64 + 1) * 512 * KIB / 512
}

// ---------------------------------------------------------------------------
// CSD decoding
// ---------------------------------------------------------------------------

#[test]
fn csd_v2_decimal_gb_capacities() {
    for gb in [4u64, 8, 16, 32, 64, 128, 256, 512, 1000, 2000] {
        let bytes = gb * GB;
        let c = c_size_for(bytes);
        let blocks = decode(csd_v2(c));
        assert_eq!(blocks, spec_blocks_v2(c), "{gb} GB");
        assert!(blocks * 512 <= bytes, "{gb} GB: decoded capacity exceeds nominal");
        assert!(bytes - blocks * 512 < 512 * KIB, "{gb} GB: lost more than one C_SIZE unit");
        // every decimal capacity up to 2 TB fits u32 sectors: no saturation anywhere
        assert_eq!(upstream_num_blocks(blocks) as u64, blocks, "{gb} GB saturated");
        assert_eq!(upstream_read_capacity10(blocks).unwrap().0 as u64, blocks - 1);
        assert_eq!(upstream_read_format_capacities(blocks) as u64, blocks);
    }
}

#[test]
fn csd_v2_binary_gib_capacities() {
    for gib in [4u64, 8, 16, 32, 64, 128, 256, 512, 1024] {
        let c = (gib * GIB / (512 * KIB) - 1) as u32;
        let blocks = decode(csd_v2(c));
        assert_eq!(blocks * 512, gib * GIB, "{gib} GiB");
        assert_eq!(upstream_num_blocks(blocks) as u64, blocks);
        assert_eq!(upstream_read_capacity16(blocks).unwrap().0, blocks - 1);
    }
}

#[test]
fn csd_v2_2tib_top_of_22_bit_field_saturates_u32_paths() {
    // C_SIZE = 0x3FFFFF -> exactly 2 TiB = 2^32 sectors (theoretical top of the field)
    let blocks = decode(csd_v2(0x3F_FFFF));
    assert_eq!(blocks, 1u64 << 32);
    assert_eq!(upstream_num_blocks(blocks), u32::MAX, "embedded-sdmmc sees one sector less");
    // SBC: 0xFFFFFFFF in READ CAPACITY(10) tells the host to use READ CAPACITY(16)
    assert_eq!(upstream_read_capacity10(blocks).unwrap().0, u32::MAX);
    assert_eq!(upstream_read_capacity16(blocks).unwrap().0, (1u64 << 32) - 1);
}

#[test]
fn csd_v2_no_16_bit_truncation_at_sdhc_sdxc_boundary() {
    // 0xFFFF -> 32 GiB; 0x10000 -> 32 GiB + 512 KiB. A 16-bit extraction would wrap here.
    assert_eq!(decode(csd_v2(0xFFFF)) * 512, 32 * GIB);
    assert_eq!(decode(csd_v2(0x1_0000)) * 512, 32 * GIB + 512 * KIB);
    let c64 = c_size_for(64 * GB);
    assert!(c64 > 0xFFFF);
    assert_eq!(decode(csd_v2(c64)), spec_blocks_v2(c64));
}

#[test]
fn csd_v2_every_bit_of_c_size_is_used() {
    for bit in 0..22 {
        let c = 1u32 << bit;
        assert_eq!(decode(csd_v2(c)), spec_blocks_v2(c), "C_SIZE bit {bit}");
    }
}

#[test]
fn csd_v2_neighbouring_fields_do_not_leak_into_c_size() {
    // Set every bit outside [69:48] (except the structure field) and check C_SIZE is unaffected.
    let noise = !((0x3F_FFFFu128) << 48) & !(3u128 << 126);
    let c = c_size_for(256 * GB);
    let csd = with_structure(csd_v2(c) | noise, 1);
    assert_eq!(decode(csd), spec_blocks_v2(c));
}

#[test]
fn csd_v1_sdsc_capacities() {
    // 1 GB-class: READ_BL_LEN 9, C_SIZE 4095? use a common layout: 2 GB = (4095+1)*2^(7+2)*2^10
    assert_eq!(decode(csd_v1(10, 4095, 7)) * 512, 2 * GIB);
    assert_eq!(decode(csd_v1(9, 4095, 7)) * 512, 1 * GIB);
    assert_eq!(decode(csd_v1(11, 4095, 7)) * 512, 4 * GIB); // non-standard 4 GB SDSC
    // smallest
    assert_eq!(decode(csd_v1(9, 0, 0)) * 512, 4 * 512);
}

#[test]
fn csd_structure_2_sduc_is_misdecoded_through_v1_path() {
    // CSD_STRUCTURE = 2 (SDUC, > 2 TB) is not handled: it falls into the v1 branch.
    // Documented limitation (SDUC is out of scope); this test pins the behaviour.
    let csd = with_structure(csd_v2(0x10_0000), 2);
    let got = decode(csd);
    assert_ne!(got, spec_blocks_v2(0x10_0000));
}

// ---------------------------------------------------------------------------
// Addressing, last sector, DMA and MSC arithmetic
// ---------------------------------------------------------------------------

#[test]
fn sdhc_block_addressing_passes_lba_through_to_last_sector() {
    for gb in [64u64, 256, 1000, 2000] {
        let blocks = decode(csd_v2(c_size_for(gb * GB)));
        let last = (blocks - 1) as u32;
        assert_eq!(upstream_sd_addr(true, last), last);
    }
}

#[test]
fn sdsc_byte_addressing_fits_for_2gb_and_wraps_only_beyond_4gib() {
    let last_2gb = (decode(csd_v1(10, 4095, 7)) - 1) as u32;
    assert_eq!(upstream_sd_addr(false, last_2gb) as u64, last_2gb as u64 * 512);
    // first LBA whose byte address no longer fits u32 (4 GiB): only a non-standard card could reach it
    assert_ne!(upstream_sd_addr(false, 1 << 23) as u64, (1u64 << 23) * 512);
}

#[test]
fn dma_burst_field_for_all_used_transfer_sizes() {
    // FS bounce buffer: up to 8 sectors; MSC ping-pong: up to 128 sectors (64 KiB)
    for sectors in [1usize, 2, 8, 64, 128] {
        let len = sectors * 512;
        assert_eq!(upstream_dma_bursts(len) as usize, len / 32 - 1);
    }
    // the 16-bit field limits one DMA to 65536 x 32 B = 2 MiB
    assert_eq!(upstream_dma_bursts(2 * 1024 * 1024), 0xFFFF);
    assert_eq!(upstream_dma_bursts(2 * 1024 * 1024 + 32), 0x0000, "would wrap above 2 MiB");
}

#[test]
fn msc_read10_lba_advance_cannot_wrap_for_cards_below_c_size_0x3fffc0() {
    // msc.rs L561-586 has no LBA range check; `lba += first_blocks` is plain u32 addition.
    // A wrap needs a SUCCESSFUL read at an LBA within 65,535 sectors of 2^32:
    // (block_count - 1) + 65535 > u32::MAX  <=>  block_count > 2^32 - 65535
    //                                       <=>  C_SIZE >= 0x3FFFC0.
    let threshold = 0x3F_FFC0u32;
    let below = decode(csd_v2(threshold - 1));
    assert!((below - 1) + 0xFFFF <= u32::MAX as u64);
    let at = decode(csd_v2(threshold));
    assert!((at - 1) + 0xFFFF > u32::MAX as u64);
    // all decimal capacities to 2 TB are below the threshold
    assert!(c_size_for(2000 * GB) < threshold);
}

#[test]
fn storage_mode_megabytes_display() {
    assert_eq!(upstream_storage_mode_mb(decode(csd_v2(c_size_for(256 * GB)))), 244_140);
    assert_eq!(upstream_storage_mode_mb(1u64 << 32), 2_097_152);
}

// ---------------------------------------------------------------------------
// Hypothesis model for stack S3 (NOT upstream code): if a decoder kept only
// 16 bits of C_SIZE, what would a card appear to be? Used to design HT-020.
// ---------------------------------------------------------------------------

fn hypothetical_c_size_16bit_capacity_bytes(card_bytes: u64) -> u64 {
    let c16 = c_size_for(card_bytes) & 0xFFFF;
    (c16 as u64 + 1) * 512 * KIB
}

#[test]
fn hypothesis_16bit_c_size_signatures() {
    // Values recorded in research/sd-card/SD_DRIVER_ANALYSIS.md section 7.
    assert_eq!(hypothetical_c_size_16bit_capacity_bytes(32 * GB), (c_size_for(32 * GB) as u64 + 1) * 512 * KIB);
    let s64 = hypothetical_c_size_16bit_capacity_bytes(64 * GB);
    assert!(s64 < 32 * GIB && s64 > 29 * GB && s64 < 30 * GB, "64 GB -> {s64}");
    let s128 = hypothetical_c_size_16bit_capacity_bytes(128 * GB);
    assert!(s128 < 32 * GIB, "128 GB -> {s128}");
}

// ---------------------------------------------------------------------------
// embedded-sdmmc 0.10.0 free-cluster search (FAT32 arm) vs. develop fix 03adea3
// ---------------------------------------------------------------------------

const RESERVED_ENTRIES: u32 = 2;
const ENTRIES_PER_BLOCK: u32 = 128; // 512 / 4

/// Transcription of find_next_free_cluster (volume.rs L1128-1158), FAT read as a slice.
fn v0_10_find_next_free(fat: &[u32], start: u32, end: u32) -> Result<u32, ()> {
    let mut current_cluster = start;
    while current_cluster < end {
        let fat_offset = current_cluster * 4;
        let block_first = (fat_offset / 512) * ENTRIES_PER_BLOCK;
        let mut this_fat_ent_offset = (fat_offset % 512) as usize;
        while this_fat_ent_offset <= 512 - 4 {
            let idx = block_first as usize + this_fat_ent_offset / 4;
            let fat_entry = fat[idx] & 0x0FFF_FFFF;
            if fat_entry == 0 {
                return Ok(current_cluster);
            }
            this_fat_ent_offset += 4;
            current_cluster += 1;
        }
    }
    Err(())
}

/// develop 03adea3: the inner loop also stops at `end`.
fn fixed_find_next_free(fat: &[u32], start: u32, end: u32) -> Result<u32, ()> {
    let mut current_cluster = start;
    while current_cluster < end {
        let fat_offset = current_cluster * 4;
        let block_first = (fat_offset / 512) * ENTRIES_PER_BLOCK;
        let mut this_fat_ent_offset = (fat_offset % 512) as usize;
        while this_fat_ent_offset <= 512 - 4 && current_cluster < end {
            let idx = block_first as usize + this_fat_ent_offset / 4;
            if fat[idx] & 0x0FFF_FFFF == 0 {
                return Ok(current_cluster);
            }
            this_fat_ent_offset += 4;
            current_cluster += 1;
        }
    }
    Err(())
}

/// alloc_cluster search part (volume.rs L1174-1196): no check of the result against `end`.
fn alloc_search(find: fn(&[u32], u32, u32) -> Result<u32, ()>, fat: &[u32], cluster_count: u32,
                next_free_hint: Option<u32>) -> Result<u32, ()> {
    let end = cluster_count + RESERVED_ENTRIES;
    let start = match next_free_hint {
        Some(c) if c < end => c,
        _ => RESERVED_ENTRIES,
    };
    match find(fat, start, end) {
        Ok(c) => Ok(c),
        Err(_) if start > RESERVED_ENTRIES => find(fat, RESERVED_ENTRIES, end),
        Err(e) => Err(e),
    }
}

/// cluster_to_block, FAT32 arm (volume.rs L380-389).
fn cluster_to_block(lba_start: u32, first_data_block: u32, spc: u32, cluster: u32) -> u32 {
    lba_start + first_data_block + (cluster - 2) * spc
}

struct Geo {
    cluster_count: u32,
    fat_entries: usize, // whole FAT sectors
    lba_start: u32,
    first_data_block: u32,
    spc: u32,
    volume_end_lba: u64,
}

/// 64 GB card, 4 MiB partition offset, 32 KiB clusters, fatgen103 sizing
/// (same numbers as `sdcap geometry --sizes 64GB --cluster-kib 32`).
fn geo_64gb() -> Geo {
    let total = 64 * GB / 512 - 8192;
    let spc = 64u64;
    let rsvd = 32u64;
    let tmp2 = (256 * spc + 2) / 2;
    let fatsz = (total - rsvd + tmp2 - 1) / tmp2;
    let clusters = (total - rsvd - 2 * fatsz) / spc;
    assert_eq!(clusters, 1_952_519);
    Geo {
        cluster_count: clusters as u32,
        fat_entries: (fatsz * 128) as usize,
        lba_start: 8192,
        first_data_block: (rsvd + 2 * fatsz) as u32,
        spc: spc as u32,
        volume_end_lba: 8192 + total,
    }
}

fn full_fat(g: &Geo) -> Vec<u32> {
    let mut fat = vec![0u32; g.fat_entries];
    for e in fat.iter_mut().take((g.cluster_count + RESERVED_ENTRIES) as usize) {
        *e = 0x0FFF_FFFF; // in use (EOC); padding entries after the last cluster stay 0
    }
    fat
}

#[test]
fn v0_10_allocates_past_end_of_full_volume() {
    let g = geo_64gb();
    let fat = full_fat(&g);
    let end = g.cluster_count + RESERVED_ENTRIES;
    assert!((end as usize) < g.fat_entries, "geometry must have FAT padding entries");
    let got = alloc_search(v0_10_find_next_free, &fat, g.cluster_count, None).unwrap();
    assert!(got >= end, "v0.10.0 returned an in-volume cluster");
    let lba = cluster_to_block(g.lba_start, g.first_data_block, g.spc, got) as u64;
    let data_region_end = (g.lba_start + g.first_data_block) as u64 + g.cluster_count as u64 * g.spc as u64;
    assert!(lba >= data_region_end, "cluster starts inside the data region");
    assert!(lba + g.spc as u64 > g.volume_end_lba, "cluster must extend past the volume end");
    assert!(alloc_search(fixed_find_next_free, &fat, g.cluster_count, None).is_err());
}

#[test]
fn v0_10_allocates_past_end_even_when_space_is_free_at_the_start() {
    let g = geo_64gb();
    let mut fat = full_fat(&g);
    for e in fat.iter_mut().skip(2).take(8) {
        *e = 0; // clusters 2..9 free
    }
    let end = g.cluster_count + RESERVED_ENTRIES;
    let hint = Some(end - 1); // allocation pointer near the end of the volume
    let got = alloc_search(v0_10_find_next_free, &fat, g.cluster_count, hint).unwrap();
    assert!(got >= end, "v0.10.0 should (wrongly) return a padding entry, got {got}");
    assert_eq!(alloc_search(fixed_find_next_free, &fat, g.cluster_count, hint), Ok(2));
}
