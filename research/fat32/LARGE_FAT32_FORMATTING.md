# Formatting >32 GB cards as FAT32 (test cards only)

**For expendable test cards only.** Formatting erases the card. Identify the card's device name
twice before running any command; a wrong device name formats the wrong disk. `sdcap` never formats
anything — these are operating-system tools run by the product owner.

Target layout for test layout **C** (root cause report §6): MBR partition table, one primary
partition starting at 4 MiB (or 1 MiB), type `0x0C` (FAT32 LBA), FAT32, **32 KiB clusters**,
2 FATs. After formatting, record `sdcap inspect <raw-device>` — the inspect output, not the
command used, is the authoritative description of what was tested.

## macOS (Disk Utility / diskutil)

```sh
diskutil list                                   # find the card, e.g. /dev/disk4 — check size!
sudo diskutil eraseDisk FAT32 TGTEST MBRFormat /dev/disk4
```
macOS chooses the cluster size itself; check it with `sdcap inspect /dev/rdisk4`. For an explicit
32 KiB cluster size use `newfs_msdos` on the partition after partitioning:
```sh
sudo diskutil unmount /dev/disk4s1
sudo newfs_msdos -F 32 -c 64 -v TGTEST /dev/rdisk4s1    # -c = sectors per cluster (64 x 512 B = 32 KiB)
```

## Linux (dosfstools)

```sh
lsblk                                           # find the card, e.g. /dev/sdX — check size!
sudo parted -s /dev/sdX mklabel msdos mkpart primary fat32 4MiB 100%
sudo parted -s /dev/sdX set 1 lba on            # type 0x0C
sudo mkfs.fat -F 32 -s 64 -n TGTEST /dev/sdX1   # -s = sectors per cluster
```

## Windows

The built-in Format dialog refuses FAT32 above 32 GB (a Windows *format utility* limit, not a
FAT32 limit — Microsoft documents that Windows mounts larger FAT32 volumes created elsewhere).
Use `diskpart` to create the MBR partition, then a third-party FAT32 formatter, or format on
macOS/Linux instead. Do not use tools that install drivers or require elevated background services.

## Layout B (small partition on a large card)

Same commands, but end the partition at 30 GiB (Linux: `mkpart primary fat32 4MiB 30GiB`;
macOS: `sudo diskutil partitionDisk /dev/disk4 2 MBR FAT32 TGTEST 30G "Free Space" FREE R` — if
your macOS version rejects this, check `diskutil listFilesystems` and `man diskutil`). Whatever
tool is used, confirm with `sdcap inspect` that partition 0 is ~30 GiB and the rest unallocated.

## Layout A (factory exFAT)

Use a new card as delivered, or the SD Association's SD Memory Card Formatter
(https://www.sdcard.org/downloads/formatter/), which restores the standard SDXC exFAT layout.
