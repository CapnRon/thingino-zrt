# ZRT boot chain in Thingino - design

Goal: a Thingino camera profile that boots via the Zeratul chain (SPL -> tag -> kernel
-> initrd) instead of U-Boot, on T23-class devices. The ZRT parts are generic across
T23 ZRT cameras; per device only the base tag (sensor init/AE/RISC-V FW), the sensor
choice, the cmdline (mem/rmem/mtdparts) and the SPL's compiled layout differ.

## A. Kernel (`thingino-linux`, branch `ingenic-t31`, 3.10.14 xburst1)

1. `arch/mips/Kconfig`, `MACH_XBURST`: `select HAVE_KERNEL_JZ_LZMA`.
   Without this `olddefconfig` silently falls back to GZIP.
2. `scripts/Makefile.lib`: add `cmd_jzlzma` (ingenic_lzmacomp.sh) and `cmd_jzuimage`
   (mkimage -C none + ingenic_mkinfo.sh). Remove/no-op the `jzhead` call in
   `arch/mips/boot/Makefile` (the SDK does not use it; mkinfo writes the header).
3. ZRT config fragment (`kernel/configs/zrt-os02g10.fragment`):
   `CONFIG_KERNEL_JZ_LZMA=y`, `CONFIG_BLK_DEV_INITRD=y`,
   `CONFIG_MMC=m`, `CONFIG_MMC_BLOCK=m`, `CONFIG_JZMMC_V12=m`.
   The MMC stack MUST be modules loaded by `S09mmc`; with `mmc_core` built in the
   image panics in `mmc_request_done` at ~55 s (see VERIFIED-STAGE1.md).
4. Fast-ISP (default for ZRT): Zeratul `arch/mips/xburst/lib/isp-t23`
   (`tx-isp-fast.c`, `libtxisp-t23*.hex`), in-kernel `drivers/media/platform/tx-isp-t23`,
   `CONFIG_VIDEO_TX_ISP=y`, sensor `.hex`. Vendor sources; carried as a kernel patch
   series outside this repo. The module-ISP path stays for pike/u-boot.
5. One localversion (`__isvp_pike_1.0__`). No Archon fork: rebuild the mmc modules
   from this tree and patch the stock ATBM blob's vermagic with
   `package/wifi-atbm6461/files/patch_vermagic.py`.

## B. Buildroot external tree

1. `Config.in`: new `BR2_THINGINO_BOOT_ZRT`; make the existing
   `select BR2_TARGET_UBOOT` conditional (`if !BR2_THINGINO_BOOT_ZRT`).
2. `Makefile` / `Makefile.utils`: boot-chain aware. For ZRT skip u-boot/env/backup/data
   and the SFC `dd` packer; use `scripts/zrt/zrt.mk` + `assemble_zrt_image.sh`.
   ZRT layout (SPL-compiled, validated):
   boot 256K@0x0, tag 352K@0x40000, kernel 2560K@0x98000, rootfs 5M@0x318000,
   recovery 2560K@0x818000, common 672K@0xA98000, system 4M@0xB40000, config 768K@0xF40000.
3. Rootfs: CPIO initramfs (`BR2_TARGET_ROOTFS_CPIO`) instead of squashfs + data.jffs2;
   post-image step packs it with jz_lzma `-1` into `[u32 len][u32 0x27051956][stream]`.
   The SPL validates `rootfs=5M@0x318000`; the container must fit 5 MiB.
4. Profile `configs/cameras/wansview_a1_t23zn_zrt/`: defconfig, `thingino.json`
   (GPIOs incl. `mmc_cd: 61`), kernel fragment, tag parameters
   (`mem=36M@0x0 rmem=28M@0x2400000`, mtdparts, bootinfo). Drop the isvp-only pike
   module tree and u-boot/squashfs/data artifacts for ZRT builds.

## C. Packages / host tools

- `thingino-zrt-spl`: installs the factory SPL blob (vendor, supplied by the builder).
- `thingino-zrt-tag`: builds the SDK `tag_generator` host tool and generates the tag.
  Default mode updates a supplied factory tag (raw 352K or full flash dump, sliced at
  0x40000); create mode uses SDK sensor parts (`--sensor_init`, `--aetab`,
  `--riscv_fw`, `--sensor_setting_mode*`) plus `--env`, `--cmdline`, `--bootinfo`,
  `--user0`, `--fwinfo`. This is what makes the profile generic across T23 ZRT devices.
- Rootfs packer and ZRT image assembler live in `scripts/zrt/`.
- ATBM: stock vendor blob (`65971e25`) with vermagic patched to the Thingino kernel,
  not the package driver, so `mcu_test`/`atbm-status` ioctls match the MCU firmware.

## D. Rootfs / init

- `S09mmc` loads `mmc_core`, `jzmmc cd_gpio_pin=61`, then ATBM (`insmod`); `mmc_block`
  on demand. This ordering/parameter set is the stable configuration.
- Persistence: `/overlay` on the ZRT `config` partition (mtd7, 768K), not the
  Thingino data partition.
- Ensure `/dev/null` exists before early apps on the initramfs path; provide
  `wpa_supplicant.conf` (or rely on MCU-stored credentials).

## E. Image, flashing, provenance

- 16 MiB raw image assembled by `assemble_zrt_image.sh`; bootrom DFU works unchanged.
  `make ota`/sysupgrade is u-boot/partition based and does not apply (v1: bootrom only).
- Emit `BUILD-MANIFEST` per image: git rev, kernel/rootfs/tag/SPL hashes, image hash.
- Vendor blobs stay external; keep them out of the upstream tree.

## Untouched

u-boot profiles (including the existing `wansview_a1_t23zn_os02g10_atbm6461`) keep
their flow. The ZRT option is additive and profile-scoped.
