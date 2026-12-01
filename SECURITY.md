# Security and Safety

## Trust model of MC-107-style firmware (current upstream)

* mc-101-boot executes whatever `.pat` files `/firmware/firmware.ini` names, on both cores, with
  full privileges. Integrity check: CRC-32 per container plus CRC-32 of expected original bytes per
  WRITE record. **There is no authenticity check** — anyone who can write to the SD card can run
  code on the instrument. Keep cards from untrusted sources out of a device running MC-107 (TG-017).
* The web patcher verifies the SHA-256 of the stock input and patched output; it does not pin the
  `.pat`/`.ini` files it packages (TG-021). Our tools will pin every packaged file.

## Reporting

Report vulnerabilities or safety problems (e.g. a procedure that risks the recovery path) privately
to the repository owner via GitHub's private vulnerability reporting, not in public issues.

## Supply chain

* Host tools use only the Python standard library.
* CI actions are pinned by tag today; SHA pinning is tracked as TG-020.
* Builds must record toolchain versions in their manifest.

## Data safety

Destructive SD tests are only run on expendable cards. `sdcap` never writes to raw devices; it
writes test files only inside `TGSDTEST/` (or an output directory you name) on a mounted volume.
