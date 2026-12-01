#!/usr/bin/env python3
#
# Copyright 2026 Twisted Genetics
#
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""sdcap — SD card capacity test tool (Twisted Genetics MC-Firmware).

Read-only analysis of a raw card or disk image:
  inspect  DEV               partition table, FAT32/exFAT parameters, validation findings
  locate   DEV PATH...       physical LBA extents of files; flags data beyond the 32 GiB boundary
  usage    DEV               scan the FAT: free/used clusters, highest allocated cluster/LBA
  geometry --sizes ...       FAT32 geometry table for nominal card capacities (no device needed)

Mounted-volume test data (writes ONLY inside <MOUNT>/TGSDTEST or an output directory you name):
  fill     MOUNT             write stamped test files (until full, --max-gib, or --until-used-gib)
  verify   MOUNT             verify stamped files; classifies corruption / aliasing / lost writes
  wavs     OUTDIR            generate test-tone WAVs + SHA-256 manifest for device import tests
  snapshot MOUNT OUT.json    SHA-256 of every file on the volume
  compare  A.json B.json     what changed between two snapshots

Test fixtures:
  mkimage  FILE --size 64G   build a sparse FAT32 *image file* (refuses block devices)

Raw devices need elevated read permission and should be unmounted first
(macOS: diskutil unmountDisk /dev/diskN, then use /dev/rdiskN). This tool
never writes to a raw device. Use only expendable cards for fill tests.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from tgsd import __version__, exfat, fat32, partition, pattern, treehash, wav  # noqa: E402
from tgsd.blockio import SECTOR, BlockReader  # noqa: E402

GiB = 1 << 30
BOUNDARY = fat32.BOUNDARY_32GIB_LBA


def parse_size(s: str) -> int:
    s = s.strip().upper()
    mult = {"K": 1 << 10, "M": 1 << 20, "G": GiB, "T": 1 << 40, "GB": 10**9, "TB": 10**12, "MB": 10**6}
    for suf in ("GB", "TB", "MB", "K", "M", "G", "T"):
        if s.endswith(suf):
            return int(float(s[: -len(suf)]) * mult[suf])
    return int(s)


def _open(args) -> BlockReader:
    return BlockReader(args.device, size_sectors=args.device_sectors)


def _volumes(dev: BlockReader):
    table = partition.read_table(dev)
    vols = []
    for p in table.partitions:
        boot = dev.read(p.start_lba)
        if exfat.is_exfat(boot):
            vols.append((p, "exfat", exfat.parse(boot)))
            continue
        try:
            vols.append((p, "fat32", fat32.Fat32Volume(dev, p.start_lba, p.num_sectors)))
        except fat32.Fat32Error as exc:
            vols.append((p, "unknown", str(exc)))
    return table, vols


def cmd_inspect(args) -> int:
    with _open(args) as dev:
        table, vols = _volumes(dev)
        out = {"device": args.device, "device_sectors": dev.size_sectors,
               "device_bytes": dev.size_sectors * SECTOR, "partition_scheme": table.scheme,
               "disk_signature": table.disk_signature, "partition_problems": table.problems, "volumes": []}
        worst = 1 if table.problems else 0
        for p, kind, v in vols:
            entry = {"partition": p.index, "type": p.type_id, "type_name": p.type_name, "start_lba": p.start_lba,
                     "sectors": p.num_sectors, "start_alignment_kib": (p.start_lba * SECTOR & -(p.start_lba * SECTOR)) // 1024
                     if p.start_lba else None, "filesystem": kind}
            if kind == "fat32":
                b = v.bpb
                checks = v.validate(dev.size_sectors)
                entry |= {
                    "oem": b.oem, "volume_label": b.volume_label.strip(), "volume_id": f"0x{b.volume_id:08X}",
                    "bytes_per_sector": b.bytes_per_sector, "cluster_bytes": v.cluster_bytes,
                    "reserved_sectors": b.reserved_sectors, "num_fats": b.num_fats, "fat_sectors": b.fat_size_32,
                    "fat_mirroring": not (b.ext_flags & 0x80), "total_sectors": v.total,
                    "cluster_count": v.cluster_count, "data_start_lba": v.data_start, "volume_end_lba": v.end_lba,
                    "root_cluster": b.root_cluster, "fsinfo": v.fsinfo(),
                    "checks": [c.__dict__ for c in checks],
                }
                if any(c.severity == "error" for c in checks):
                    worst = 1
            elif kind == "exfat":
                entry |= v
                if v["problems"]:
                    worst = 1
            else:
                entry["error"] = v
            out["volumes"].append(entry)
    if args.json:
        print(json.dumps(out, indent=2))
        return worst
    print(f"device {out['device']}: {out['device_sectors']:,} sectors ({out['device_bytes'] / 1e9:.2f} GB, "
          f"{out['device_bytes'] / GiB:.2f} GiB)  scheme={out['partition_scheme']}")
    for prob in out["partition_problems"]:
        print(f"  PARTITION PROBLEM: {prob}")
    for e in out["volumes"]:
        print(f"  partition {e['partition']}: type {e['type']} ({e['type_name']}) start LBA {e['start_lba']:,} "
              f"(aligned {e['start_alignment_kib']} KiB) sectors {e['sectors']:,} fs={e['filesystem']}")
        if e["filesystem"] == "fat32":
            print(f"    cluster {e['cluster_bytes'] // 1024} KiB, {e['cluster_count']:,} clusters, FAT {e['fat_sectors'] * SECTOR / 2**20:.1f} MiB x{e['num_fats']}, "
                  f"data@{e['data_start_lba']:,}, end@{e['volume_end_lba']:,}, label '{e['volume_label']}', OEM '{e['oem']}'")
            print(f"    FSInfo: {e['fsinfo']}")
            for c in e["checks"]:
                print(f"    {c['severity'].upper():7s} {c['code']}: {c['message']}")
        elif e["filesystem"] == "exfat":
            print(f"    exFAT cluster {e['cluster_bytes'] // 1024} KiB, {e['cluster_count']:,} clusters, rev {e['revision']}"
                  "  (exFAT is a Phase 2 research item; not readable by this tool)")
            for prob in e["problems"]:
                print(f"    PROBLEM: {prob}")
        else:
            print(f"    not parsed: {e.get('error')}")
    return worst


def _fat_volume(dev: BlockReader, index: int | None):
    _, vols = _volumes(dev)
    fats = [(p, v) for p, k, v in vols if k == "fat32" and (index is None or p.index == index)]
    if not fats:
        raise SystemExit("no FAT32 volume found (use --partition N to choose)")
    return fats[0][1]


def cmd_locate(args) -> int:
    boundary = int(args.boundary_gib * GiB) // SECTOR
    rc = 0
    with _open(args) as dev:
        vol = _fat_volume(dev, args.partition)
        results = []
        for path in args.paths:
            try:
                e = vol.lookup(path)
                exts, problems = vol.extents(e)
            except fat32.Fat32Error as exc:
                results.append({"path": path, "error": str(exc)})
                rc = 1
                continue
            hi = max((x.end for x in exts), default=None)
            lo = min((x.lba for x in exts), default=None)
            beyond = sum(max(0, x.end - max(x.lba, boundary)) for x in exts)
            results.append({"path": path, "size": e.size, "first_cluster": e.first_cluster, "extents": len(exts),
                            "lowest_lba": lo, "highest_lba_exclusive": hi,
                            "sectors_beyond_boundary": beyond, "entirely_beyond_boundary": lo is not None and lo >= boundary,
                            "problems": problems,
                            "extent_list": [[x.lba, x.sectors] for x in exts] if args.verbose else None})
            if problems:
                rc = 1
    if args.json:
        print(json.dumps({"boundary_lba": boundary, "results": results}, indent=2))
        return rc
    print(f"boundary: {args.boundary_gib} GiB = absolute LBA {boundary:,}")
    for r in results:
        if "error" in r:
            print(f"  {r['path']}: ERROR {r['error']}")
            continue
        where = ("ENTIRELY BEYOND boundary" if r["entirely_beyond_boundary"]
                 else f"{r['sectors_beyond_boundary']:,} sector(s) beyond boundary" if r["sectors_beyond_boundary"]
                 else "below boundary")
        print(f"  {r['path']}: {r['size']:,} B, {r['extents']} extent(s), LBA {r['lowest_lba']}..{r['highest_lba_exclusive']} -> {where}")
        for p in r["problems"]:
            print(f"    PROBLEM: {p}")
        if args.verbose:
            for lba, n in r["extent_list"]:
                print(f"    extent LBA {lba:,} +{n:,}")
    return rc


def cmd_usage(args) -> int:
    with _open(args) as dev:
        vol = _fat_volume(dev, args.partition)
        scan = vol.scan_fat()
        fi = vol.fsinfo()
    hi_lba = vol.cluster_lba(scan.highest_allocated_cluster) + vol.spc if scan.highest_allocated_cluster else None
    out = {"clusters": vol.cluster_count, "free": scan.free_clusters, "used": scan.used_clusters, "bad": scan.bad_clusters,
           "highest_allocated_cluster": scan.highest_allocated_cluster, "highest_allocated_lba_exclusive": hi_lba,
           "allocated_beyond_32gib": bool(hi_lba and hi_lba > BOUNDARY),
           "fsinfo_free_count": fi["free_count"],
           "fsinfo_matches_scan": fi["free_count"] in (0xFFFFFFFF, scan.free_clusters)}
    print(json.dumps(out, indent=2))
    return 0 if out["fsinfo_matches_scan"] else 1


def cmd_geometry(args) -> int:
    part_start = args.part_start
    rows = []
    for s in args.sizes.split(","):
        size = parse_size(s)
        vol = size // SECTOR - part_start
        for ck in args.cluster_kib:
            spc = ck * 1024 // SECTOR
            g = fat32.fat32_geometry(vol, spc)
            rows.append({
                "nominal": s, "bytes": size, "cluster_kib": ck, "clusters": g.cluster_count, "fat_type": g.fat_type,
                "fat_mib_each": round(g.fat_bytes / 2**20, 2), "free_bitmap_kib": round(g.cluster_count / 8 / 1024, 1),
                "valid_fat32": g.fat_type == "FAT32" and g.cluster_count <= fat32.FAT32_MAX_CLUSTERS,
                "over_win2000_cluster_cap": g.cluster_count > fat32.WIN2000_FASTFAT_MAX_CLUSTERS,
                "sectors_fit_u32": size // SECTOR <= 0xFFFFFFFF,
                "beyond_32gib": size > 32 * GiB,
            })
    if args.json:
        print(json.dumps(rows, indent=2))
        return 0
    hdr = f"{'nominal':>8} {'cluster':>8} {'clusters':>13} {'FAT MiB':>9} {'bitmap KiB':>11} {'FAT32?':>7} {'>W2k cap':>9} {'u32 LBA':>8}"
    print(hdr)
    for r in rows:
        print(f"{r['nominal']:>8} {str(r['cluster_kib']) + 'K':>8} {r['clusters']:>13,} {r['fat_mib_each']:>9} "
              f"{r['free_bitmap_kib']:>11} {str(r['valid_fat32']):>7} {str(r['over_win2000_cluster_cap']):>9} {str(r['sectors_fit_u32']):>8}")
    return 0


def _progress_bytes(n: int) -> None:
    print(f"\r  written {n / GiB:8.2f} GiB", end="", file=sys.stderr, flush=True)


def cmd_fill(args) -> int:
    root = Path(args.mount)
    if not root.is_dir():
        raise SystemExit(f"{root} is not a directory (pass the card's mount point)")
    res = pattern.fill(root, file_size=int(args.file_gib * GiB) // pattern.BLOCK * pattern.BLOCK,
                       max_bytes=int(args.max_gib * GiB) if args.max_gib else None,
                       stop_at_used=int(args.until_used_gib * GiB) if args.until_used_gib else None,
                       progress=None if args.quiet else _progress_bytes)
    print(file=sys.stderr)
    print(json.dumps(res, indent=2))
    return 0


def cmd_verify(args) -> int:
    res = pattern.verify(Path(args.mount),
                         progress=None if args.quiet else lambda i, n: print(f"\r  verified {i}/{n} files", end="",
                                                                              file=sys.stderr, flush=True))
    print(file=sys.stderr)
    print(json.dumps(res if args.verbose else {k: v for k, v in res.items() if k != "per_file"}, indent=2))
    return 0 if res["result"] == "PASS" else 1


def cmd_wavs(args) -> int:
    m = wav.write_set(Path(args.outdir), args.count, args.seconds, args.run_id, not args.no_info)
    print(f"wrote {len(m['files'])} WAV files + TGTWAV.JSN to {args.outdir}")
    return 0


def cmd_snapshot(args) -> int:
    snap = treehash.snapshot(Path(args.mount))
    treehash.save(snap, Path(args.out))
    print(f"{len(snap['files'])} files hashed -> {args.out}")
    return 0


def cmd_compare(args) -> int:
    diff = treehash.compare(treehash.load(Path(args.before)), treehash.load(Path(args.after)))
    allowed = set(args.allow or [])
    unexpected = [p for p in diff["changed"] + diff["removed"] if not any(p.startswith(a) for a in allowed)]
    diff["unexpected"] = unexpected
    print(json.dumps(diff, indent=2))
    return 1 if unexpected else 0


def cmd_mkimage(args) -> int:
    from tgsd import fsimage
    img = fsimage.Fat32Image(args.file, parse_size(args.size), cluster_bytes=args.cluster_kib * 1024,
                             part_start=args.part_start)
    print(f"created sparse image {args.file}: {img.geo.cluster_count:,} clusters of {args.cluster_kib} KiB, "
          f"FAT {img.geo.fat_bytes / 2**20:.1f} MiB x2")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="sdcap", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--version", action="version", version=f"sdcap {__version__}")
    sub = ap.add_subparsers(dest="cmd", required=True)

    def dev_args(p):
        p.add_argument("device", help="raw device or image file (opened read-only)")
        p.add_argument("--device-sectors", type=int, help="override device size (sectors) if it cannot be detected")
        p.add_argument("--partition", type=int, help="partition index (default: first FAT32)")

    p = sub.add_parser("inspect"); dev_args(p); p.add_argument("--json", action="store_true"); p.set_defaults(fn=cmd_inspect)
    p = sub.add_parser("locate"); dev_args(p); p.add_argument("paths", nargs="+")
    p.add_argument("--boundary-gib", type=float, default=32.0); p.add_argument("--json", action="store_true")
    p.add_argument("-v", "--verbose", action="store_true"); p.set_defaults(fn=cmd_locate)
    p = sub.add_parser("usage"); dev_args(p); p.set_defaults(fn=cmd_usage)
    p = sub.add_parser("geometry"); p.add_argument("--sizes", default="32GB,64GB,128GB,256GB,512GB,1TB,2TB")
    p.add_argument("--cluster-kib", type=int, nargs="+", default=[32, 64]); p.add_argument("--part-start", type=int, default=8192)
    p.add_argument("--json", action="store_true"); p.set_defaults(fn=cmd_geometry)
    p = sub.add_parser("fill"); p.add_argument("mount"); p.add_argument("--file-gib", type=float, default=1.0)
    p.add_argument("--max-gib", type=float); p.add_argument("--until-used-gib", type=float)
    p.add_argument("--quiet", action="store_true"); p.set_defaults(fn=cmd_fill)
    p = sub.add_parser("verify"); p.add_argument("mount"); p.add_argument("--quiet", action="store_true")
    p.add_argument("-v", "--verbose", action="store_true"); p.set_defaults(fn=cmd_verify)
    p = sub.add_parser("wavs"); p.add_argument("outdir"); p.add_argument("--count", type=int, default=12)
    p.add_argument("--seconds", type=float, default=2.0); p.add_argument("--run-id", default="")
    p.add_argument("--no-info", action="store_true"); p.set_defaults(fn=cmd_wavs)
    p = sub.add_parser("snapshot"); p.add_argument("mount"); p.add_argument("out"); p.set_defaults(fn=cmd_snapshot)
    p = sub.add_parser("compare"); p.add_argument("before"); p.add_argument("after")
    p.add_argument("--allow", nargs="*", help="path prefixes allowed to change"); p.set_defaults(fn=cmd_compare)
    p = sub.add_parser("mkimage"); p.add_argument("file"); p.add_argument("--size", required=True)
    p.add_argument("--cluster-kib", type=int, default=32); p.add_argument("--part-start", type=int, default=8192)
    p.set_defaults(fn=cmd_mkimage)
    args = ap.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    raise SystemExit(main())
