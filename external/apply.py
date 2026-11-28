#!/usr/bin/env python3
"""Apply the ZRT integration to a thingino-firmware checkout.

Usage: python3 external/apply.py /path/to/thingino-firmware

Copies new files, adds BR2_THINGINO_BOOT_ZRT and the package Config.in sources,
makes the U-Boot select conditional, includes scripts/zrt/zrt.mk and wraps the
U-Boot SFC image pack so it is skipped for ZRT builds.
Idempotent. Kernel patches are applied separately to the kernel tree.
"""
import os, re, shutil, sys

HERE = os.path.dirname(os.path.abspath(__file__))
FILES = os.path.join(HERE, "files")
root = sys.argv[1] if len(sys.argv) > 1 else "."
assert os.path.isfile(os.path.join(root, "Config.in")), "not a thingino-firmware checkout"
assert os.path.isfile(os.path.join(root, "Makefile")), "not a thingino-firmware checkout"

# 1. copy new files
for dp, _, fs in os.walk(FILES):
    rel = os.path.relpath(dp, FILES)
    for f in fs:
        if f.endswith(".lzma") or f == "Config.in.lzma":
            continue
        src = os.path.join(dp, f)
        dst = os.path.join(root, rel, f)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(src, dst)

# 2. Config.in: boot chain + conditional u-boot + package sources
p = os.path.join(root, "Config.in")
s = open(p).read()
if "BR2_THINGINO_BOOT_ZRT" not in s:
    s = s.replace("\tselect BR2_TARGET_UBOOT\n",
                  "\tselect BR2_TARGET_UBOOT if !BR2_THINGINO_BOOT_ZRT\n", 1)
    s += """
config BR2_THINGINO_BOOT_ZRT
\tbool "ZRT fast-boot chain (SPL + tag + initrd)"
\tdefault n
\thelp
\t  Boot via the Zeratul chain instead of U-Boot: factory SPL, generated
\t  tag, uImage.jzlzma kernel and an initrd rootfs. Vendor blobs are
\t  supplied by the builder (see thingino-zrt).

source "$BR2_EXTERNAL_THINGINO_PATH/package/thingino-zrt-spl/Config.in"
source "$BR2_EXTERNAL_THINGINO_PATH/package/thingino-zrt-tag/Config.in"
"""
    open(p, "w").write(s)

# 3. include zrt.mk from the top-level Makefile
m = os.path.join(root, "Makefile")
s = open(m).read()
if "scripts/zrt/zrt.mk" not in s:
    s += "\nifeq ($(BR2_THINGINO_BOOT_ZRT),y)\ninclude $(BR2_EXTERNAL_THINGINO_PATH)/scripts/zrt/zrt.mk\nendif\n"
    open(m, "w").write(s)

# 4. Makefile.utils: skip the U-Boot SFC pack for ZRT
u = os.path.join(root, "Makefile.utils")
s = open(u).read()
if "BR2_THINGINO_BOOT_ZRT" not in s:
    a = s.find("# SFC (SPI flash) firmware image")
    b = s.find("# create data partition image")
    if a != -1 and b != -1 and a < b:
        s = (s[:a] + "ifneq ($(BR2_THINGINO_BOOT_ZRT),y)\n" + s[a:b] +
             "endif # !BR2_THINGINO_BOOT_ZRT\n\n" + s[b:])
        open(u, "w").write(s)

print("applied thingino-zrt integration to", os.path.abspath(root))
print("next: set the profile paths (SPL, factory tag, lzma tool, base image)")
print("      and apply kernel/patches/* to the kernel build tree.")
