> **Historical audit — wrong dump for the current target.** The user has
> corrected the target to V14.0.1.0.SJGMIXM. Do not treat the fstab,
> packaging, modules, or init findings below as facts about that ROM. See
> [the corrected target audit](miui14-surya-v14.0.1-stock-audit.md).

# Surya MIUI 14 stock compatibility audit

This audit compares the source at `7a68d2621` (4.14.156 with partial
4.14.157 backports) and `arch/arm64/configs/vendor/sdmsteppe-perf_defconfig`
with the supplied **Surya Global V14.0.2.0.SJGMIXM, Android 12** dump. It
is a static source review, not proof that a built kernel boots or can unlock
existing data. The device-mapper configuration change described below has not been built or device-tested.

Stock inputs:

* [boot/ramdisk/fstab.qcom](https://www.gitgud.io/okbuddygsi-dumps/poco/surya/-/raw/surya_global-user-12-RKQ1.211019.001-V14.0.2.0.SJGMIXM-release-keys/boot/ramdisk/fstab.qcom)
* [bootRE/ikconfig](https://www.gitgud.io/okbuddygsi-dumps/poco/surya/-/raw/surya_global-user-12-RKQ1.211019.001-V14.0.2.0.SJGMIXM-release-keys/bootRE/ikconfig) (extracted stock configuration, reporting Linux/arm64 4.14.180)
* [boot/img_info](https://www.gitgud.io/okbuddygsi-dumps/poco/surya/-/raw/surya_global-user-12-RKQ1.211019.001-V14.0.2.0.SJGMIXM-release-keys/boot/img_info)

## Findings

| Stock requirement or observation | Source / defconfig observation | Assessment |
| --- | --- | --- |
| `/data`: F2FS, `inlinecrypt`, `fileencryption=aes-256-xts:aes-256-cts:v2+inlinecrypt_optimized` | `fs/f2fs/super.c` has no `inlinecrypt` mount token; unknown tokens return `-EINVAL`. `fs/crypto/policy.c` rejects a policy version other than 0; `fs/crypto/keyinfo.c` rejects contexts other than format V1. | **Blocking mismatch:** v2 is not implemented by this fscrypt code. If userspace passes `inlinecrypt` unmodified to F2FS, the mount also fails. How this ROM's fs_mgr passes the flag has not been verified. Do not accept the option as a no-op or change the policy to v1: that would not implement the stock encryption format. |
| `/data`: key directory `/metadata/vold/metadata_encryption` | The defconfig enables `CONFIG_DM_DEFAULT_KEY`; `drivers/md/dm-default-key.c` implements target version 1.0.0 and accepts exactly four arguments (`mode key dev_path start`), using Qualcomm's legacy inline encryption interface. | **Needs verification:** the dump entry indicates a metadata-encryption setup, but neither the target arguments the stock vold actually sends nor the on-disk encryption layout have been verified. Merely enabling this target does not establish compatibility. |
| `/data`: `reserve_root=32768,resgid=1065,fsync_mode=nobarrier`, quota and filesystem checkpoint | The F2FS parser recognizes the first three options, including the `nobarrier` value. Defconfig enables F2FS and quota; F2FS has a `checkpoint=enable/disable` parser. | Source-level evidence only; the stock fs_mgr flags and checkpoint behavior must be tested end-to-end. |
| `/system`, `/system_ext`, `/product`, `/vendor`: ext4, logical partitions and AVB | Defconfig enables ext4, device mapper and dm-verity/FEC. | Components exist; this does not verify first-stage partition creation, verity keys, device tree, or the built configuration. |
| `/metadata`, `/cache`, `/vendor/dsp`, `/mnt/vendor/persist`: ext4; firmware and removable storage: vfat | Defconfig enables ext4 and vfat. | Filesystem drivers are configured; mount options, block nodes and security labels remain to be tested. |
| Zram: `zramsize=50%,zram_backingdev_size=512M` | `CONFIG_ZRAM=y`; `CONFIG_ZRAM_WRITEBACK` is absent from the defconfig and its Kconfig default is `n`. | Both stock `ikconfig` and the newly generated `.config` have `CONFIG_ZRAM_WRITEBACK` disabled, despite the fstab entry. Do not enable it merely based on fstab; stock init/vold behavior remains to be checked. |
| UFS sysfs path includes `1d84000.ufshc`; USB controller command line is `a600000.dwc3` | Qualcomm UFS, UFS ICE and DWC3 MSM are enabled; the source also contains SDMMAGPIE controller nodes. | Address and configuration evidence only; the actual selected DTB/DTBO and driver operation are not validated. |
| Boot image reports gzip, page size 4096 and offsets in `boot/img_info` | These are boot image packaging properties, not proof of the kernel's memory page size or DTB selection. | Preserve the stock packaging parameters when constructing an image; no image has been built or inspected. |

## Required work before claiming MIUI 14 compatibility

1. Identify and integrate a complete, compatible fscrypt v2 and optimized
   inline-encryption implementation, including key lifecycle, F2FS integration,
   block layer and Qualcomm UFS ICE; verify compatibility with existing stock
   data and stock userspace. The dump's fstab specifies the required behavior
   but does not itself supply a matching implementation.
2. Verify the exact stock vold default-key target protocol and metadata
   encryption format. A target with the same name is not enough.
3. Compare the actual stock DTB/DTBO, generated kernel configuration, boot image
   and vendor module interfaces; check checkpoint and zram behavior.
4. Build with the requested `sdmsteppe-perf_defconfig` and Proton Clang when
   build testing is authorized. Test on a recoverable device with backups,
   including boot, first-stage mounts, AVB, `/data` unlock after reboot and
   credential changes, file I/O, checkpoint/OTA, USB and UFS. Never format
   `/data` as a compatibility test without explicit authorization.

## Stock kernel configuration comparison

The dump provides an extracted `bootRE/ikconfig`; this is stronger evidence than
inferring options from fstab. Configuration symbols alone do not establish
identical implementations or ABIs. The stock kernel is 4.14.180, not the
4.14.156 base of this branch.

* Stock has `CONFIG_DM_SNAPSHOT=y` and `CONFIG_DM_BOW=y`. Both implementations
  exist in this tree, but were disabled in the generated configuration. The
  `sdmsteppe-perf_defconfig` now requests both built-in. A fresh configuration
  generation confirmed both plus their `DM_BUFIO` dependency. This aligns
  availability of targets, **not** their behavior or on-disk compatibility;
  no OTA or checkpoint test has been run.
* Stock has `CONFIG_FS_ENCRYPTION_INLINE_CRYPT=y`,
  `CONFIG_SCSI_UFS_CRYPTO=y`, and `CONFIG_SCSI_UFS_CRYPTO_QTI=y`. This tree
  uses a different legacy interface (`CONFIG_SCSI_UFS_QCOM_ICE=y`); the stock
  symbols are not defined by its Kconfig. Renaming options cannot supply the
  missing block-crypto/fscrypt functionality.
* Stock has `CONFIG_FS_VERITY=y`, `CONFIG_FS_VERITY_BUILTIN_SIGNATURES=y`,
  `CONFIG_INCREMENTAL_FS=y`, and `CONFIG_ANDROID_BINDERFS=y`. These Kconfig
  symbols were not found in this source. Determine stock userspace use and
  dependencies before a backport; absence is a compatibility risk, not proof of
  an immediate boot failure. The legacy binder device list is configured.
* Stock has `CONFIG_AW8624_HAPTIC_J20C=y` and `CONFIG_TARGET_PROJECT_J20C=y`;
  these exact Kconfig symbols were not found in this source. The generated
  configuration has `CONFIG_AW8624_HAPTIC=y`. Do not assume these are
  interchangeable; compare stock DT, driver interfaces and vendor userspace.
* Stock and generated configurations both have `CONFIG_ZRAM_WRITEBACK` off;
  the fstab's `zram_backingdev_size` alone does not justify changing it.
  Both have `CONFIG_QTI_PDC_SDMMAGPIE=y`, and both have `CONFIG_EXFAT_FS=m`.
  Module binary/version compatibility remains unverified.

## Additional stock init, crypto and hardware tracing

* [Stock `vendor/etc/fstab.qcom`](https://www.gitgud.io/okbuddygsi-dumps/poco/surya/-/raw/surya_global-user-12-RKQ1.211019.001-V14.0.2.0.SJGMIXM-release-keys/vendor/etc/fstab.qcom)
  has the same relevant `/data` and swap entries as the boot ramdisk fstab.
  [Stock `init.target.rc`](https://www.gitgud.io/okbuddygsi-dumps/poco/surya/-/raw/surya_global-user-12-RKQ1.211019.001-V14.0.2.0.SJGMIXM-release-keys/vendor/etc/init/hw/init.target.rc)
  calls `mount_all --early`, waits for keymaster before `mount_all --late`,
  and calls `swapon_all /vendor/etc/fstab.qcom` on boot completion. This
  establishes the intended sequence, not whether any particular operation
  succeeds on this kernel.
* The same init file writes `lz4` to `/sys/block/zram0/comp_algorithm`, while
  its own stock `ikconfig` has `CONFIG_CRYPTO_LZ4` disabled. The generated
  config here also disables it. In this tree `zcomp_available_algorithm()`
  checks registered compressors and the store returns `-EINVAL` when unavailable.
  Do not infer successful LZ4 selection or change stock behavior solely from
  the init line; an unobserved stock module or runtime behavior may matter.
* The legacy source has a materially different crypto data path:
  `fs/crypto/fscrypt_ice.c` selects hardware processing for regular files using
  `FS_ENCRYPTION_MODE_PRIVATE`; `keyinfo.c` requires an inline-capable queue
  for that mode and derives a key; `fs/f2fs/data.c` manages legacy BIO crypto
  metadata, and `drivers/md/dm-default-key.c` sets its default key only when
  BIO key/skip fields allow. These are observations about this tree, **not**
  evidence that the stock v2 optimized IV, key derivation, metadata encryption,
  or DUN layout are supported. All must match before touching existing data.
* Both the stock and generated configs enable `CONFIG_MODVERSIONS` and enforce
  module signatures (`CONFIG_MODULE_SIG_FORCE=y`, SHA-512). They also enable
  `EXFAT_FS=m`. Matching those flags does not make stock `.ko` files loadable:
  signing certificate trust, version magic and symbol CRCs still need actual
  comparison. Do not disable signature enforcement as a substitute for that
  verification. Module locations and the stock signing certificate have not
  been established by this audit.
* [Stock USB init](https://www.gitgud.io/okbuddygsi-dumps/poco/surya/-/raw/surya_global-user-12-RKQ1.211019.001-V14.0.2.0.SJGMIXM-release-keys/vendor/etc/init/hw/init.qcom.usb.rc)
  creates configfs functions for mass storage, MTP, PTP, accessory, audio,
  MIDI, FunctionFS and Qualcomm GSI, and names `a600000.dwc3`. The generated
  config enables the corresponding gadget function families; it does not
  establish that their ABI or runtime operation matches stock.
* The stock [decompiled DT overlay](https://www.gitgud.io/okbuddygsi-dumps/poco/surya/-/raw/surya_global-user-12-RKQ1.211019.001-V14.0.2.0.SJGMIXM-release-keys/dtbodts/01_dtbdump_qcom,sdmmagpie-idp.dts)
  identifies `qcom,sdmmagpie-idp`, board ID `<0x22 0x0>` and MSM ID
  `<0x16d 0x0>`. The source `sdmmagpie-idp-overlay.dts` declares the same
  identifiers (`34`, `365`). This corrects the earlier use of Atoll source
  nodes as a proxy for board matching. Identifier agreement does not verify
  the full compiled DTB/DTBO, peripherals, fixups or overlay selection.
* Stock and generated configs both specify 4 KiB ARM64 pages, eight CPUs and
  `HZ=100`. These are config matches, not a kernel ABI or module compatibility
  guarantee.

Stock kernel binary and runtime logs have not been analyzed here. The fstab and
image metadata are necessary evidence but cannot prove the ROM boots, or that
existing encrypted user data can be decrypted.
