# thingino-zrt

Integration of the **Zeratul (ZRT) fast-boot chain** into the Thingino build system,
for T23-class Ingenic cameras (first target: Wansview A1, T23ZN + OS02G10 + ATBM6461).

ZRT replaces the U-Boot chain with: factory **SPL** -> generated **tag** (env + cmdline +
bootinfo) -> kernel **uImage.jzlzma** -> **initrd** rootfs (cpio wrapped in a jz_lzma
container) -> recovery/common/system/config partitions.

This repo is the clean, saved state of that work:

- `docs/DESIGN.md` - the changes Thingino master needs, file by file.
- `docs/VERIFIED-STAGE1.md` - what has been built, flashed and observed on hardware,
  with exact hashes and the reproducible recipe.
- `kernel/patches/` - the kernel changes that were actually applied and tested.
- `kernel/configs/zrt-os02g10.fragment` - the ZRT kernel config deltas.
- `external/` - new files and an apply script for a `thingino-firmware` checkout.
- `tools/` - the host tools used (tag update, rootfs container, image assembler,
  module layout, manifest generator).
- `manifest/BUILD-MANIFEST-stage1b.json` - hashes of the verified Stage-1 image and inputs.

## Rebased branch

`CapnRon/thingino-firmware` branch `zrt-stage1` (commit `4d48ceb`) on top of
upstream master `d1d2699` (2026-11-28). See `docs/REBASE-20261128.md`.

## Status

Stage 1 (kernel merge, boot chain, modules, initrd, WiFi) is **hardware-verified**:
the unified pike kernel boots the ZRT initrd, reaches login and brings up WiFi, with
zero panics over 130 s. Full details and hashes in `docs/VERIFIED-STAGE1.md`.

Pending: fast-ISP in-kernel (stage 2), compression stages (`-5`/`-7`), the generic
tag package wiring into a full Thingino build, and bootrom-only flashing docs for the
final profile.

## Not included

No vendor blobs are stored here: the ZRT SPL, Ingenic SDK/ISP/Zeratul sources, the
ATBM6461 firmware/driver and sensor calibration data remain external (proprietary).
Neither are credentials or device identifiers. See `NOTICE.md`.

## Apply to a Thingino checkout

```sh
git clone https://github.com/themactep/thingino-firmware thingino
cd thingino && git checkout master
python3 /path/to/thingino-zrt/external/apply.py .
```

The kernel patches are applied to the kernel build tree / branch (see
`docs/VERIFIED-STAGE1.md` for the exact commands).
