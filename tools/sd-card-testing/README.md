# sdcap — SD card capacity test tool

```
python tools/sd-card-testing/sdcap.py --help
```

| Command | Touches | Purpose |
|---|---|---|
| `inspect DEV` | read-only | partition table, FAT32/exFAT parameters, validation findings |
| `locate DEV PATH…` | read-only | physical LBA extents of files; proves data lies beyond 32 GiB |
| `usage DEV` | read-only | FAT scan: free/used, highest allocated cluster, FSInfo consistency |
| `geometry` | none | FAT32 cluster/FAT sizes for 32 GB…2 TB |
| `fill MOUNT` | writes `MOUNT/TGSDTEST/` | self-identifying test data (stops when full or at a limit) |
| `verify MOUNT` | read-only | classifies failures: payload_corrupt / **aliased** (wraparound) / stale / erased / garbage |
| `wavs OUTDIR` | writes OUTDIR | 220–440 Hz semitone test tones + SHA-256 manifest |
| `snapshot MOUNT OUT` / `compare A B` | read-only | detect unexpected changes anywhere on the card |
| `mkimage FILE --size 64G` | writes FILE (regular files only) | sparse FAT32 test image |

Raw device examples: macOS `/dev/rdisk4` (after `diskutil unmountDisk /dev/disk4`, run with sudo),
Linux `/dev/sdX`, Windows `\\.\PhysicalDrive2` (Administrator). If size detection fails, pass
`--device-sectors`. Python 3.11+, standard library only.

Host-tested on Linux with synthetic images up to 2 TB (sparse). Raw-device use on real cards and on
macOS/Windows is **not yet tested** (TG-022).
