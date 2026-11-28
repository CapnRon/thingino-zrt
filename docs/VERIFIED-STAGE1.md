# Verified Stage 1 - Thingino (pike) kernel on the ZRT boot chain

Status: **hardware-verified** on a Wansview A1 (T23ZN, OS02G10, ATBM6461, 16 MiB NOR,
factory SPL `230911-T23ZN-907c2e1-MP`). Boot to login, WiFi up, no panic for 130 s.

## Result

- Chain: factory SPL -> pinned tag -> `uImage.jzlzma` (pike kernel) -> initrd rootfs.
- Kernel: `Linux 3.10.14__isvp_pike_1.0__` built from the Thingino kernel branch with
  `CONFIG_KERNEL_JZ_LZMA=y`, `CONFIG_BLK_DEV_INITRD=y`, `CONFIG_MMC=m`,
  `CONFIG_MMC_BLOCK=m`, `CONFIG_JZMMC_V12=m`.
- Userspace: the pinned ZRT userspace (Thingino target minus isvp-only modules),
  mmc stack installed as modules in the layout the init scripts expect.
- Console: `Initial ramdisk at: 0x80600000`, initramfs unpack, login prompt.
- Network: ATBM6461 loaded, MCU watchdog disabled, `wlan0` up, DHCP lease obtained.
- 130 s watch: 0 `Kernel panic`/`Oops`, 48 pings OK (2 losses during boot).

## Image and inputs (md5 / sha256)

| artifact | size | md5 | sha256 |
|---|---|---|---|
| `ZRT_s1_unified_mmckomod_20261129.bin` (image) | 16,777,216 | `bc14399c335446043c7d9a27b64ecf98` | `9e55b6680471d8874e8fc38d153cecacd28f96012ad3f4e34e467e8b8c299f9c` |
| `uImage.jzlzma` (kernel) | 2,069,698 | `4ef39052e6910115fca9cf2aff074933` | see manifest |
| `rootfs.jzlzma` (container) | 5,107,771 | `651c627090cb65e54e82b62428f56e50` | see manifest |
| tag (352 KiB) | 360,448 | `404a5491227e4b6881136e9e8bc34b63` | see manifest |
| base image (pinned) | 16,777,216 | `9a149caa61e7bea2b2230aede8ba27aa` | see manifest |
| `mmc_core.ko` | 134,540 | `f82a6d98bc4f820acf6486541e0a8796` | |
| `mmc_block.ko` | 39,108 | `43551732e82dfa117fd46ef1d3572359` | |
| `jzmmc.ko` | 31,476 | `87acf36795dd2389feb7294e1d999ae3` | |
| `atbm6461_wifi_sdio.ko` | 294,188 | `f7a55b6c82d8c4ce9415cb9c93bcf959` | |

The machine-readable copy is `manifest/BUILD-MANIFEST-stage1b.json`.

## Kernel changes applied (see `kernel/patches/`)

1. `arch/mips/Kconfig` (`MACH_XBURST`): `select HAVE_KERNEL_JZ_LZMA` - otherwise
   `olddefconfig` falls back to GZIP and the JZ_LZMA choice is unavailable.
2. `scripts/Makefile.lib`: `cmd_jzlzma` (SDK `ingenic_lzmacomp.sh`) and
   `cmd_jzuimage` (`mkimage -C none` + `ingenic_mkinfo.sh`). The tree already had
   `scripts/ingenic_hardlzma/` tools; only the commands were missing.
3. `arch/mips/boot/Makefile`: drop the `jzhead` call - the SDK does not use it and
   the tree defines no `cmd_jzhead` (it made the recipe fail with
   `Syntax error: ";" unexpected`). `ingenic_mkinfo.sh` writes the header.
4. Config fragment: `kernel/configs/zrt-os02g10.fragment`.

Build and output:

```sh
make -C <linux-build-tree> ARCH=mips CROSS_COMPILE=<thingino>/host/bin/mipsel-linux- \
     uImage modules -j8
# -> arch/mips/boot/uImage.jzlzma, size 2,069,698 B
#    Image Name: Linux-3.10.14__isvp_pike_1.0__, Load Address: 80010000
```

## Module layout (what made it stable)

```
/usr/lib/modules/3.10.14__isvp_pike_1.0__/
  kernel/drivers/mmc/core/mmc_core.ko
  kernel/drivers/mmc/card/mmc_block.ko
  kernel/drivers/mmc/host/jzmmc.ko        (from jzmmc_v12.ko; S09mmc: modprobe jzmmc)
  extra/atbm6461_wifi_sdio.ko             (stock 65971e25, vermagic -> pike)
  modules.dep
```

`modules.dep`: `jzmmc.ko: mmc_core.ko`, `mmc_block.ko: mmc_core.ko`,
`extra/atbm...: jzmmc.ko mmc_core.ko`. All modules carry
`vermagic=3.10.14__isvp_pike_1.0__ preempt mod_unload MIPS32_R1 32BIT`.

The ATBM blob is the device's stock vendor driver (`65971e25`), vermagic-patched to
the Thingino kernel, not the package driver, so `mcu_test`/`atbm-status` ioctls match
the MCU firmware.

## Failure before the fix (why modules matter)

With the same kernel but `mmc_core` built in, the image crashed at 55.58 s:

```
CPU 0 Unable to handle kernel paging request at virtual address 00000020
epc == 8020b4e4   ra == c0061198   BadVA 0x20
Modules linked in: atbm6461_wifi_sdio(O) jzmmc_v12
Kernel panic - not syncing: Fatal exception in interrupt
```

`0x8020b4e4` = `mmc_request_done` (built-in `mmc_core`), called from the `jzmmc_v12`
module. With the mmc stack as modules loaded by `S09mmc`, the same userspace ran
130 s clean. This is the key configuration requirement for ZRT builds.

## Rootfs container

`rootfs.jzlzma` = `[u32 comp_size LE][u32 0x27051956 LE][jz_lzma stream]`, built from
a cpio initramfs with the SDK LZMA tool at `-1` (dict 64 KiB, props `0x46` - the
profile the SPL hardware decompressor is proven with). The SPL validates
`rootfs=5M@0x318000`; the container must fit 5 MiB.

## Flash procedure (verified)

```
relay: 2=high 3=high 5=high   (strap off, power off, WDT bypass off)   1.5 s
relay: 2=low  3=low  5=low    (DFU entry)                             9 s
thingino-dfu -b ; thingino-dfu -l
thingino-dfu --alt flash -w <image> --verify     # Verify OK: 16777216 bytes match
relay: 2=high 5=high 3=high   (strap off, bypass off, power off)       1.5 s
relay: 3=low ; 0.5 s ; 5=low  (power on, then WDT bypass on)
```

## Known limitations

- No in-kernel fast-ISP yet: the Raptor stack needs `/dev/tx-isp`; this test proves
  the boot chain, login and WiFi only (stage 2 adds `arch/mips/xburst/lib/isp-t23`
  + `tx-isp-t23` + sensor hex + `CONFIG_VIDEO_TX_ISP=y`).
- Compression stages `-5`/`-7` (larger dict) not yet boot-tested; `-1` is verified.
- OTA/sysupgrade is u-boot/partition based; v1 uses bootrom full-image flashing.
- The tag is the pinned device tag; generic generation is in
  `scripts/zrt/make_zrt_tag.sh` + `thingino-zrt-tag` (factory tag or SDK parts).
