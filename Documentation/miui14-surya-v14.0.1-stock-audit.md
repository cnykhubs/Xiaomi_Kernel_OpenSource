# Surya MIUI 14 V14.0.1.0.SJGMIXM: corrected stock audit

The user corrected the stock dump to [Android-Dumps/poco/surya](https://gitlab.com/Android-Dumps/poco/surya). Its default branch is **V14.0.1.0.SJGMIXM**; its README identifies Android 12 and kernel 4.14.190. This is not the V14.0.2.0.SJGMIXM dump used in the [previous audit](miui14-surya-stock-compatibility.md). Do not transfer results between these ROMs without verification.

This is an initial static audit against the corrected dump, not proof of boot, encrypted-data access, OTA or hardware compatibility. An incremental `Image.gz-dtb` build succeeded; no device testing has been performed. See `STATE.md` and `audit/surya-build-5.log`.

## Confirmed stock data and comparison

* [boot/ramdisk/fstab.default](https://gitlab.com/Android-Dumps/poco/surya/-/raw/V14.0.1.0.SJGMIXM/boot/ramdisk/fstab.default) and [fstab.emmc](https://gitlab.com/Android-Dumps/poco/surya/-/raw/V14.0.1.0.SJGMIXM/boot/ramdisk/fstab.emmc) both specify F2FS `/data`, `inlinecrypt`, `fileencryption=ice`, `wrappedkey`, quota and `checkpoint=fs`; `/metadata` is ext4 with `wrappedkey`. Do **not** describe these entries as `v2+inlinecrypt_optimized`: that was from the wrong dump. The fstab alone does not establish the actual fscrypt policy version, key wrapping or metadata encryption protocol, selection of these fstabs at runtime, or the ioctl sequence used by this ROM.
* Current F2FS `fs/f2fs/super.c` does not recognize an `inlinecrypt` mount option and rejects unknown options. Whether this ROM passes it unmodified to the kernel has not been checked. Current fscrypt accepts policy version 0 and context format V1 only; the `FS_ENCRYPTION_MODE_PRIVATE` legacy ICE path does not in itself prove compatibility with `fileencryption=ice,wrappedkey`. In particular, wrapped-key provisioning and on-disk formats remain unverified. Do not silently accept the flag or reformat existing data.
* [bootRE/ikconfig](https://gitlab.com/Android-Dumps/poco/surya/-/raw/V14.0.1.0.SJGMIXM/bootRE/ikconfig) reports `CONFIG_FS_ENCRYPTION_INLINE_CRYPT=y`, `CONFIG_SCSI_UFS_CRYPTO=y`, `CONFIG_SCSI_UFS_CRYPTO_QTI=y` and block inline encryption with fallback. The current tree instead uses the older `CONFIG_SCSI_UFS_QCOM_ICE` path. Config names alone cannot establish compatibility of hardware key handling.
* That stock config also has `CONFIG_DM_SNAPSHOT=y` and `CONFIG_DM_BOW=y`. Both are now requested in this branch's `sdmsteppe-perf_defconfig`, consistent with this corrected dump as well. Target version, interfaces and checkpoint behavior are not validated.
* [Stock vendor init](https://gitlab.com/Android-Dumps/poco/surya/-/raw/V14.0.1.0.SJGMIXM/vendor/etc/init/hw/init.target.rc) invokes `/vendor/bin/modprobe` for many audio modules during early-init and waits for keymaster before late mounts. [Stock modules.load](https://gitlab.com/Android-Dumps/poco/surya/-/raw/V14.0.1.0.SJGMIXM/vendor/lib/modules/modules.load) lists audio modules, `qca_cld3_wlan.ko`, `exfat.ko` and others. This ROM therefore has a concrete module ABI dependency; it is not enough that generic sound/WLAN support is enabled.
* The corrected stock configuration has module signature enforcement, SHA-512 and MODVERSIONS. The generated current config has these too, but the stock module signature certificate, version magic, symbol CRCs and dependency graph have not been compared. Stock modules may fail to load against a rebuilt kernel. Do not disable signature enforcement, force-load modules or claim compatibility merely because these config flags match.
* The [stock boot image metadata](https://gitlab.com/Android-Dumps/poco/surya/-/raw/V14.0.1.0.SJGMIXM/boot/img_info) reports gzip, boot image page size 4096, DTB size 3274651, and `androidboot.usbcontroller=a600000.dwc3`. The command line and DTB size differ from the wrong dump. Boot image page size is a packaging property; preserve this ROM's own metadata when a boot image is eventually assembled.
* The stock config enables binderfs, fs-verity, incremental FS and F2FS inline encryption. The corresponding Kconfig symbols are absent from the current source. Whether each is exercised by this ROM requires further investigation; absence does not by itself prove a boot failure.

## Fstab option boundary and checkpoint audit

The columns in `boot/ramdisk/fstab.default` matter. For the `/data` line,
`reserve_root=32768`, `resgid=1065`, `fsync_mode=nobarrier`, `discard`, and
`inlinecrypt` are in the **mount-options** column. In this source,
`fs/f2fs/super.c` recognizes the first four F2FS-specific options, including
`fsync_mode=nobarrier`, but does not recognize `inlinecrypt`. `noatime`,
`nosuid`, and `nodev` are VFS flags, not evidence of F2FS parser support.
Parser recognition is not proof of correct filesystem or encryption behavior.

By contrast, `quota`, `fileencryption=ice`, `wrappedkey` and `checkpoint=fs`
are in the **fs_mgr flags** column. Do not assert that the literal
`checkpoint=fs` is passed to F2FS. The candidate F2FS parser accepts only
`checkpoint=enable` or `checkpoint=disable`, and has checkpoint handling and
`F2FS_IOC_WRITE_CHECKPOINT`; the requested defconfig also contains
`CONFIG_QUOTA=y` and `CONFIG_DM_BOW=y`. None of that establishes that this
ROM's fs_mgr/vold uses the same mount/remount and rollback protocol or that OTA
rollback works. Likewise `quota` in fs_mgr flags does not alone prove which
quota mount flags or syscalls vold uses. Stock binary tracing, matching actual
on-disk features, and safe device tests remain necessary.

## Boot image packaging and generated DTBs

The stock [boot metadata](https://gitlab.com/Android-Dumps/poco/surya/-/raw/V14.0.1.0.SJGMIXM/boot/img_info)
separately lists `kernel=kernel`, `dt=dtb.img`, `format=gzip`, page size 4096,
`kernel_size=14617138` and `dtb_size=3274651`. This describes the unpacked
stock image; it does not establish whether the stock kernel payload also
contains appended DTBs, nor does it identify the selected board DT.

The successful candidate target `Image.gz-dtb` is built by
`arch/arm64/boot/Makefile` by concatenating `Image.gz` and `DTB_OBJS`. That
makefile computes `DTB_OBJS` using `find $(obj)/dts/ -name \*.dtb` rather
than the separately computed `DTB_LIST`; consequently it may include stale or
unrelated DTBs in an incremental output directory and ordering is not fixed
by an explicit board list. A successful concatenation therefore is not proof
of the stock DTB layout, ordering or compatibility. In particular, do not
combine this file with stock `dtb.img` or package/flash a boot image without
first examining the stock payload, identifying the actual selected DTB/DTBO,
and verifying the relevant bootloader image format. DTC warnings are recorded
in `audit/surya-build-5.log` and have not been device-validated.

The dump also has [vendor/etc/fstab.default](https://gitlab.com/Android-Dumps/poco/surya/-/raw/V14.0.1.0.SJGMIXM/vendor/etc/fstab.default),
whose `/data` and `/metadata` entries match those observed in the boot ramdisk
`fstab.default`. This additional copy does not establish which one the ROM
selects at each boot phase.

## Further source comparison

* Stock `bootRE/ikconfig` has `CONFIG_ZRAM_WRITEBACK=y` and
  `CONFIG_MIUI_ZRAM_MEMORY_TRACKING=y`, unlike the old, incorrect dump.
  `CONFIG_ZRAM_WRITEBACK` is implemented here and is now requested in the
  defconfig; configuration generation confirms it is enabled. The stock
  MIUI-specific memory tracking symbol is not defined in this source. The
  fstab specifies `zramsize=1073741824` but not a backing-device argument;
  whether stock userspace configures one elsewhere and whether the existing
  writeback code matches stock remain unverified. No runtime test has run.

* The corrected stock `ikconfig` has `CONFIG_EXT4_FS_POSIX_ACL=y`. The
  previously generated config had it disabled. This branch now requests it in
  `sdmsteppe-perf_defconfig`; a fresh configuration generation confirmed it
  and `CONFIG_FS_POSIX_ACL=y`. This aligns a filesystem feature, not a complete
  mount or security-label test. F2FS POSIX ACL and tmpfs xattrs were already
  enabled in the generated config.
* [Stock `modules.dep`](https://gitlab.com/Android-Dumps/poco/surya/-/raw/V14.0.1.0.SJGMIXM/vendor/lib/modules/modules.dep)
  lists a dependency chain from `audio_machine_talos.ko` through modules
  including `audio_q6`, `audio_apr`, `audio_q6_notifier`, `audio_q6_pdr`, and
  `audio_snd_event`. Stock `init.target.rc` requests audio modules in
  `early-init`. The availability of ALSA core is not proof this device-specific
  stack works. These filenames have no corresponding `audio_machine_talos` or
  `audio_wglink` source files in this checkout; that observation does not prove
  no equivalent exists elsewhere or that stock modules cannot load.
* The generated config enforces module signatures and modversions. Public stock
  module filenames and dependencies are known, but their actual signer, vermagic
  and symbol CRCs, and the candidate kernel's exported symbols and certificate,
  have not been extracted and compared. This environment has not loaded a stock
  binary module; do not claim that a specific module is accepted or rejected.
* The corrected dump contains multiple decompiled base trees and overlays. One
  [SDMMAGPIE QRD overlay](https://gitlab.com/Android-Dumps/poco/surya/-/raw/V14.0.1.0.SJGMIXM/dtbodts/09_dtbdump_qcom,sdmmagpie-qrd.dts)
  identifies board ID `0xb` and MSM ID `0x16d`, whereas the earlier, different
  dump included an IDP overlay with board ID `0x22`. This does not identify the
  overlay chosen on the actual phone; preserve the corrected dump's images and
  determine selection before replacing any DTB/DTBO.

## Additional ROM interface checks

* Stock `ikconfig` disables forced module unloading but retains ordinary module
  unloading, MODVERSIONS and signature enforcement. The defconfig now matches
  those settings; a fresh configuration generation confirmed each. This does
  not establish that any stock binary module can load.

* The corrected stock `init.target.rc` explicitly `insmod`s
  `qca_cld3_wlan.ko`, `exfat.ko`, and `mi_memory.ko` at boot. A matching
  `modules.load` entry alone does not mean these modules can load on this
  kernel. The exact modules need signature, vermagic, symbol CRC and runtime
  checks. WLAN/SD-card/MIUI memory interfaces cannot be declared working.
* That init file grants access to vibrator calibration nodes `cali`,
  `cali_save`, `f0_save`, `osc_save` and `osc_cali` beneath I2C device 3-005a.
  In this tree `drivers/misc/aw8624_haptic/aw8624.c` declares four of those
  attributes, but no `cali_save`. This is a concrete interface difference,
  not proof that this driver is selected or that a missing chmod stops boot.
  Do not invent an alias: semantics, actual DT binding, binary access patterns
  and permissions of the stock J20C driver must be checked first.
* Correct stock `ikconfig` reports `CONFIG_ARM64_TAGGED_ADDR_ABI=y`. This
  checkout does not expose that symbol and searches did not find the tagged
  address control prctls; it does contain some address-untagging helpers.
  Those helpers alone are not proof of equivalent Android userspace ABI.
  The necessary backport and runtime expectations remain to be assessed.
* The corrected stock `ikconfig` reports `CONFIG_ARM64_SW_TTBR0_PAN=y`, while
  the generated config currently leaves it disabled. The source contains that
  Kconfig option. It changes sensitive ARM64 user-access behavior, so it has
  not been switched solely on the basis of the name; review with the upstream
  ARM64 changes and perform build and device testing before alignment.

## Targeted configuration cross-check

A 34-symbol subset transcribed from this dump's `bootRE/ikconfig` was compared
with the generated `sdmsteppe-perf_defconfig` configuration after the alignment
changes. Fourteen symbols differ in the sample: stock enables
`ANDROID_BINDERFS`, `ARM64_SW_TTBR0_PAN`, `ARM64_TAGGED_ADDR_ABI`,
`AW8624_HAPTIC_J20C`, `BLK_INLINE_ENCRYPTION`,
`BLK_INLINE_ENCRYPTION_FALLBACK`, `FS_ENCRYPTION_INLINE_CRYPT`, `FS_VERITY`,
`FS_VERITY_BUILTIN_SIGNATURES`, `INCREMENTAL_FS`, `MIUI_ZRAM_MEMORY_TRACKING`,
`SCSI_UFS_CRYPTO` and `SCSI_UFS_CRYPTO_QTI`, while it disables
`AW8624_HAPTIC`. Only the software PAN and the older AW8624 symbols are defined
in the candidate generated config; the other stock symbol names are absent.
Different names do not establish equivalence or lack of all equivalent
functionality. This sample is **not** a complete configuration comparison.

The stock configuration is from a different source generation, so enabling
missing names cannot implement tagged-pointer ABI, wrapped-key ICE, verified
files or stock vibrator semantics. Prioritize verifying or porting real
implementations and their interfaces over blindly changing the defconfig.

## Reproducible complete configuration comparison

`scripts/compare-kconfig.py` compares the full stock `bootRE/ikconfig` with a
freshly generated candidate `.config`, reporting both changed values and
symbols absent from either file. Example after placing the stock file locally:

```
python3 scripts/compare-kconfig.py /path/to/stock-ikconfig /path/to/output/.config
python3 scripts/compare-kconfig.py /path/to/stock-ikconfig /path/to/output/.config --prefix CONFIG_F2FS
```

This is a comparison tool, not a compatibility test. The stock ikconfig has since been imported; see the complete comparison below. Unit tests exercise parser and CLI edge cases with
synthetic files; they do not test the kernel or ROM.

## Imported init and candidate encryption/checkpoint interfaces

The imported stock `boot/ramdisk/init` is an AArch64 ELF binary. Its printable
strings include `checkpoint=fs`, `checkpoint=block`, `wrappedkey`,
`wrappedkey_v0`, `fileencryption=`, `inlinecrypt_optimized`, and the message
`Kernel does not support checkpoint=disable:[n]%, trying without.` These
strings show code or data exists in this binary, not that a particular branch
runs on this device or that the listed option is passed to the kernel. In
particular, the actual target fstab uses `inlinecrypt`, not
`inlinecrypt_optimized`; do not substitute one for the other.

The candidate F2FS parser accepts `checkpoint=enable` and
`checkpoint=disable` literally, but rejects a `disable:[n]%` suffix. The init
string suggests a possible fallback path, but strings alone cannot establish
when it is taken, whether it is safe for this ROM's OTA rollback, or what
mount calls occur. Likewise, candidate `CONFIG_PFK_WRAPPED_KEY_SUPPORTED` is
`n`. In this tree the only references found to that symbol are its Kconfig
entry and two other boards' defconfigs; merely enabling that flag is not
evidence that wrapped keys, stock ioctl sequences or on-disk data will work.
See `audit/surya-userspace-static.log` for the bounded static evidence. The
vold/keymaster implementations, encryption policy and real device behavior
remain unverified. Do not format data or fake support for an unknown mount
option.

Stock `STATIC_USERMODEHELPER=y` with an empty path differed from the original
candidate `n`. It is now aligned in the defconfig after a bounded build and
CRC comparison; see the follow-up below. In the candidate `kernel/umh.c` the
empty path makes `call_usermodehelper_exec` return without launching a helper.
This is behavior-sensitive and still requires runtime validation.

## Binary DT and boot cross-check

The imported `boot/kernel` is exactly one gzip stream with no trailing bytes
outside that stream; this does not exclude data embedded in the decompressed
payload. `boot/dtb.img` is 3,274,651 bytes and consists of 16 consecutive
FDT-header-sized records; offsets, sizes and SHA-256 hashes are recorded in
`audit/surya-stock-dt-comparison.log`. Index 11 is an SDMMAGPIE base whose
root has MSM ID `0x16d` and board ID `0`. This inventory alone does not prove
what the bootloader selects.

A fresh `dtbs` build with Proton Clang completed with warnings; see
`audit/surya-dtbs-5.log`. Decompiling the candidate QRD/IDP DTBs gives root
MSM ID `0x16d` and board IDs `0xb`/`0x22`, matching the respective stock
QRD/IDP overlay identifiers. The stock base plus overlay representation and
the candidate complete DTBs are not directly interchangeable based on these
identifiers alone. The stock `boot/dtb.img` and separate kernel stream differ
structurally from blindly using the branch's `Image.gz-dtb`; do not package
or flash without verifying the bootloader's actual format and selection.

As an attempted deeper comparison, upstream `fdtoverlay` from dtc commit
`81891f1efd3abd9b2eeba0d3ad6afc4424767351` returned `FDT_ERR_BADOVERLAY` for
both imported QRD and IDP overlays applied to the extracted SDMMAGPIE base.
The cause and the dump extractor's transformations are not established; this
is not proof that the original stock device fails. Until the overlay format or
on-device applied tree is verified, a semantic DT diff and camera pinctrl
compatibility remain blocked. Stock QRD overlay `__symbols__` uses the
original `cam_sensor_rear/front_*` names, while this branch renamed the PM8009
labels to avoid duplicate labels; impact depends on actual overlay handling.

### Follow-up: local fixup name ambiguity

An instrumented copy of dtc/libfdt identified the immediate standard
`FDT_ERR_BADOVERLAY`: while traversing `__local_fixups__`, lookup of the
unqualified child `qcom,dsi-display` resolved instead to sibling
`qcom,dsi-display@0`; the selected node lacks `qcom,dsi-display-list`. This
happened for both stock QRD and IDP overlays. A temporary experiment changing
libfdt to exact-only child matching made both overlay commands return success.
The diagnostic patch and outputs are recorded in
`audit/surya-fdtoverlay-diagnostic.patch` and
`audit/surya-fdtoverlay-diagnostic.log`.

The change affects global libfdt lookup semantics, not merely this fixup, so
these experiment outputs are **not established to match bootloader behavior**
and must never be flashed. They can guide a carefully scoped structural
comparison; the actual bootloader selection and applied tree remain unverified.

### Raw structural diffs (diagnostic only)

With the experimental exact-name overlay outputs described above and fresh
candidate DTBs from `audit/surya-dt-comparison-build.log`, the complete raw
node/property comparisons are:

* `audit/surya-idp-experimental-fdt-diff.tsv`: 120 stock-only nodes, 3
  candidate-only nodes, 2,547 stock-only properties, 881 candidate-only
  properties, and 2,201 properties with different bytes.
* `audit/surya-qrd-experimental-fdt-diff.tsv`: 130 stock-only nodes, 38
  candidate-only nodes, 2,487 stock-only properties, 1,000 candidate-only
  properties, and 2,049 properties with different bytes.

`scripts/compare-fdt-structure.py` inventories exact paths and hashes raw
property bytes; 3 synthetic tests cover absent/empty properties, changed data,
and invalid/trailing input. **These counts are not counts of incompatible
features**: phandle renumbering, byte representation, overlay reconstruction,
and other build differences can change raw values without changing semantics.
Both the selected board and the experimental merger's equivalence to the real
bootloader remain unverified. In the reconstructed IDP tree the touchscreen
and haptic nodes appear at `/soc/spi@0x880000/touchscreen` and
`/soc/i2c@0x884000/haptic@5A`; neither appears in the standalone candidate IDP
DTB. This observation cannot by itself predict the final device tree if a
bootloader applies a separately supplied overlay.

## Touch and haptic DT representation

The stock IDP overlay (`dtbodts/16_dtbdump_qcom,sdmmagpie-idp.dts`)
contains an enabled Novatek `novatek,NVT-ts-spi` node and an enabled haptic
node with `awinic,aw8624_haptic` and `ti,drv2624` compatibles. Candidate
`touchscreen.dtsi` uses the same Novatek compatible, reset/interrupt GPIO
numbers 8/9, `swrst-n8-addr=0x3f0fe`, `spi-rd-fast-addr=0x3f310`, and SPI
frequency 8 MHz; candidate `haptic.dtsi` has the same compatible strings and
reset/interrupt GPIO numbers 63/26. These checks are a small property sample,
not proof of equal pinctrl, firmware, calibration, driver behavior or even
that IDP is the selected overlay.

Both candidate source includes occur in `sdmmagpie-idp-overlay.dts`, not in
`sdmmagpie-idp.dts`. A decompile of the freshly built candidate IDP and QRD
standalone DTBs did **not** contain either the Novatek or AW8624 compatible
string. The compared stock and candidate configs both leave
`BUILD_ARM64_DT_OVERLAY` disabled; this config fact alone does not explain how
the stock DTBO image was generated or selected. It does mean one must not
assume the successful candidate `Image.gz-dtb` provides the stock overlay or
those nodes. Whether an independently supplied overlay binds correctly to an
appended DTB has not been demonstrated; the earlier `fdtoverlay` attempt
failed. The stock `init.target.rc` names `cali_save`, absent in the candidate
AW8624 source, and stock enables J20C-specific touchscreen and haptic symbols
which are absent from this older source. These facts reinforce the need for
runtime/device and driver-source verification, not speculative aliases.

## Stock module binary inventory (preliminary)

All 39 imported stock `.ko` files were inspected as ELF64 and contain the
module-signature trailer and `__versions` sections. Reproduce the inventory
with `scripts/audit-stock-modules.py` (requires pyelftools and OpenSSL); the
results are `audit/surya-stock-module-inventory.tsv` and
`audit/surya-stock-module-crcs.tsv`. These list metadata and 2,689 recorded
CRC entries. Detached signature verification is documented separately below.

All 39 report vermagic `4.14.190-perf-g9365b7d6fb08 SMP preempt mod_unload
modversions aarch64` and `module_layout` CRC `0x6968ee15`. Their PKCS#7
signer identifier reports issuer `CN=Build time autogenerated kernel key`,
serial `4B29D6A09A1A4C42E6CE6C8B93CDF9F770BC1F66`, and SHA-512; the
signatures contain no embedded certificates. A common issuer name is not a
public-key identity and cannot establish trust or verify a signature.

A matching **public certificate** was extracted from the decompressed stock
`boot/kernel` at byte offset 29,665,024, DER length 1,357. Its DER SHA-256 is
`6e82206b05d6b7676b7245bda7c6960bf11de157ba036876459b9569d8500705`; the
PEM encoding is saved as `audit/surya-stock-module-signer.pem`. With that
certificate, `scripts/verify-stock-modules.py` verified all 39 detached PKCS#7
signatures (`audit/surya-stock-signature-verification.tsv`, OpenSSL `-noverify`
checks signature integrity but not certificate trust). Flipping one byte in a
temporary copy of `audio_apr.ko` made verification fail. This verifies the
imported modules against that certificate, not authenticity of the original
ROM image, runtime kernel trust, or module ABI.

The candidate's in-progress rebuild has generated a different public signing
certificate: serial `5CDA8F2A112A6B8BB3B3219F554A217C86A4879F`, SHA-256
fingerprint `34552697e9c8cc07b71312fb69421b97139bc82f033f7ed683d9f9d7cac66727`.
This is build-specific; the corresponding private key stays outside the repo.
The candidate config enforces module signatures, and its extra built-in
trusted-keys path is empty. No conclusion is drawn about any possible runtime
key provisioning; stock certificates and candidate trust must be checked.

Version-string differences alone do **not** prove rejection: under
`CONFIG_MODVERSIONS`, this tree's `same_magic()` skips the release portion
when the module has CRCs. The mandatory `module_layout` CRC and exported
symbol CRCs still have to match, as do signature enforcement, exported
symbols, dependencies and runtime semantics. Do not disable enforcement or
force-load stock modules.

## Candidate module ABI comparison: incompatibility confirmed

A fresh Proton Clang candidate build completed with `BUILD_EXIT=0` in
`audit/surya-abi-build.log`; candidate `Module.symvers` is preserved as
`audit/surya-candidate-Module.symvers` and the compared config is byte-identical
to `audit/surya-candidate.config`. Its release is
`4.14.156-perf-g4ea06459d`. Five pre-existing working-tree changes beneath
`drivers/{nvme/,}target` were present, but the generated config disables
`NVME_TARGET` and `TARGET_CORE`; this is still a reproducibility limitation.
The build image is temporary and is **not validated for flashing**.

Every stock module carries `module_layout` CRC `0x6968ee15`; this candidate's
`module_layout` CRC is `0x984aa0ed`. With `CONFIG_MODVERSIONS=y`,
`kernel/module.c` checks that specific CRC before loading, so all 39 stock
modules are expected to fail that check even if their signatures were trusted.
This is independent of the release-string handling explained above.

The full 2,689 stock version entries compared against the candidate's vmlinux
exports give **1,152 matches, 1,468 mismatches and 69 absent from the candidate
symvers** (`audit/surya-stock-vs-candidate-crcs.tsv`). Missing entries could be
provided by other stock modules; they are not automatically missing runtime
symbols. CRC equality is not proof of equivalent behavior, and the counts are
module-symbol entries, not independent failures or distinct symbols. Reproduce
with `scripts/compare-module-crcs.py`; 5 script tests pass.

The new build's generated public signing certificate is saved as
`audit/surya-candidate-build-signer.pem`. Its public key differs from the stock
certificate, and verification of all 39 stock signatures against this
certificate failed (`audit/surya-stock-signatures-vs-candidate-key.tsv`). The
candidate enables `MODULE_SIG_FORCE`, has `SYSTEM_TRUSTED_KEYS=""`, and does
not reserve an extra certificate slot; its checked-in signing path generates a
new key per clean build. Therefore stock-signed modules are not accepted by
this build's configured built-in trust as-is. Even importing the stock public
certificate would not solve the independently confirmed `module_layout` and
other CRC differences. Do not force-load modules, relax enforcement, or assume
that re-signing changes their binary ABI. A compatible module source/build and
safe device testing are still needed.

## Full generated configuration comparison

The stock `bootRE/ikconfig` imported from dump commit
`47617823f73a3288ee5d42c611e0e22a339512ab` was compared against a newly
generated candidate using Proton Clang 13 (`kdrag0n/proton-clang` commit
`9fb011b183fe7e69b04b873ef6533b4b077e3c5e`) and
`vendor/sdmsteppe-perf_defconfig`. The configuration command succeeded in
`audit/surya-config-comparison.log`; the candidate is
`audit/surya-candidate.config` and all differences are in
`audit/surya-stock-config-diff.tsv`.

There are 243 symbol differences: 27 have values present in both files, 175
are absent from the candidate and 41 are absent from stock. Absence is not
the same as `n` and can reflect Kconfig version, dependency visibility or a
renamed feature. This is a complete textual comparison, not proof of complete
behavioral compatibility. The newly generated config is not claimed identical
to the lost earlier build output.

Additional differences meriting investigation include stock `CONFIG_PSI=y`,
`CONFIG_BPF_JIT=y`, `CONFIG_TASK_DELAY_ACCT=y`, `CONFIG_UTS_NS=y`,
`CONFIG_NETFILTER_XT_TARGET_DSCP=y` and `CONFIG_USB_CONFIGFS_F_UAC2/UVC=y`
versus candidate `n`; and stock `DEBUG_FS=n` versus candidate `y`. The static
usermode helper difference from that historical snapshot is now aligned. These are
not blanket instructions to toggle features: interfaces, dependencies,
security and device behavior require individual review. Stock also names
`TOUCHSCREEN_NT36xxx_HOSTDL_SPI_J20C`, while the candidate has the older
`TOUCHSCREEN_NT36xxx_HOSTDL_SPI`; names alone do not show equivalence.

## Next validation

1. Determine which fstab the stock init/fs_mgr actually reads and how `ice` and `wrappedkey` are translated into kernel calls, key types and on-disk policies. Trace the target's vold/keymaster and UFS interfaces; do not infer a policy version from the previous ROM.
2. Compare actual stock module metadata, signatures and exported-symbol versions with a generated kernel and matching modules; determine a viable signed module strategy. Audit the entire stock audio and WLAN dependency chain.
3. Compare this dump's DTB and DTBO with the intended build and its board-specific display, touch, camera, fingerprint, audio and haptic drivers. Previous dump DT identities do not prove this dump's device tree matches.
4. When authorized, build with Proton Clang and the requested defconfig, then test boot, data unlock, USB, audio, WLAN, telephony, OTA/checkpoints and suspend on a recoverable device with a backup. The existing user data must not be formatted as a test without explicit authorization.

### Stock vold and cryptfshw executable evidence

The pinned dump's actual `system/system/bin/vold` and cryptfshw service were
imported as audit inputs (manifest `ENCRYPTION-IMPORT-MANIFEST.txt`). Their ELF
headers, SHA-256 hashes, dependencies and selected literal strings are in
`audit/surya-vold-encryption-static.log`. Vold contains `wrappedkey_v0`,
`+wrappedkey_v0`, `wrappedkey`, messages about v1/v2 fscrypt key specifiers,
`inlinecrypt_optimized`, `ro.crypto.dm_default_key.options_format.version`,
and a checkpoint fallback message. The service depends on `libcryptfshwhidl.so`;
vold depends on `libcryptfs_hw.so`. These are evidence of included code paths,
not evidence that any particular path, encryption policy version, device-mapper
format, or fallback actually runs on this device. The candidate's legacy
fscrypt/dm-default-key implementation cannot be certified compatible from
strings; actual runtime and on-disk policy remain unverified.

The imported `vendor/lib64/libcryptfshwhidl.so` has HIDL implementation
symbols for setKey, updateKey, clearKey and setIceParam and references
`libcryptfshwcommon.so` (see `audit/surya-cryptfshwhidl-static.log`).
Symbol presence alone does not link this interface to the specific wrapped-key
path used by vold or prove its compatibility with the candidate kernel.

The pinned `vendor/lib64/libcryptfshwcommon.so` (manifest
`CRYPTFSHW-COMMON-IMPORT-MANIFEST.txt`, evidence
`audit/surya-cryptfshwcommon-static.log`) imports `QSEECom_create_key`,
`QSEECom_update_key_user_info`, `QSEECom_wipe_key` and `ioctl`; it contains
`/dev/icesdcc` and `/dev/qseecom` literals. Candidate and stock configs both
set `CONFIG_QSEECOM=y`. Neither a device path nor a symbol establishes which
branch is used for this UFS-backed device, the actual ioctl ABI, or whether
file-encryption wrapped keys follow this HAL path. No data access or device
modification was attempted.

### Stock kernel gzip payload

`scripts/audit-arm64-gzip-image.py` verifies a single gzip stream with no
trailing bytes, checks the decompressed ARM64 Image header, and scans all
payload bytes for FDT magic. Stock `boot/kernel` decompresses to 35,305,488
bytes and has **zero** occurrences of uncompressed FDT magic, so it contains
no uncompressed FDT inside that payload. The gzip stream itself has no bytes
appended after it. Complete hashes and header fields are recorded in
`audit/surya-stock-gzip-payload.log`; three synthetic tests cover the parser.
This does not rule out other encodings or prove the bootloader's selection of
the separately dumped `boot/dtb.img` and overlays, nor does it make a
candidate image safe to flash.

### Stock module providers for candidate-missing names

For the 69 consumer-symbol entries absent from the candidate vmlinux
`Module.symvers`, `scripts/audit-stock-module-providers.py` searched the 39
stock module ELF symbol tables for `__ksymtab_` definitions and compared
provider names with the stock `modules.dep`. The complete result is
`audit/surya-candidate-missing-stock-providers.tsv`: 63 entries have a stock
module provider named in the consumer's `modules.dep`; six have none among
the supplied stock modules (five consumed by `mi_memory.ko`, one by
`wil6210.ko`). These counts are entries, not unique names. This is a
**name-only** analysis: it does not compare provider CRCs, establish the
exports of stock vmlinux, or establish candidate loadability. The existing
module_layout CRC and signature blockers still apply to all 39 modules.

### Cross-module CRC verification

`scripts/compare-stock-module-providers.py` independently examines each
stock module's defined `__ksymtab_` entries and corresponding absolute
`__crc_` ELF symbols, then compares those CRC values to imports from the
other supplied stock modules. It found 63 provider/consumer rows (49 unique
symbols across 13 consumers), and **63/63 CRCs match**. Results are in
`audit/surya-stock-module-provider-crcs.tsv`; these are exactly the 63
stock-module-provider entries previously absent from candidate vmlinux
`Module.symvers`. Two synthetic tests cover absolute CRC parsing and
conflicting CRC rejection. This is evidence of consistency within this stock
module subset, not proof of successful loading or matching the candidate
kernel: the candidate rejects the common `module_layout` CRC and does not
trust their stock signer. Stock vmlinux exports and runtime ordering were not
verified by this comparison.

### Low-memory manager and isolated PSI experiment

The exact dump's lmkd executable, lmkd init service and two build.prop files
were imported; see `LMKD-IMPORT-MANIFEST.txt` and `audit/surya-lmkd-static.log`.
The binary contains references to PSI monitors, vmpressure and the in-kernel
lowmemorykiller interface. The system property file sets
`ro.lmk.psi_complete_stall_ms=35`; the vendor property file sets
`ro.lmk.use_minfree_levels=true`. Only these two property files were inspected;
property precedence, runtime values and selected branches are not proven.
Stock config has `PSI=y`, `TASK_DELAY_ACCT=y` and
`ANDROID_LOW_MEMORY_KILLER=n`; the baseline has the opposite values. The
candidate tree implements PSI including pollable triggers.

An isolated clean-output Proton Clang build changed only those three settings
and completed successfully (exit 0). Config, log, Module.symvers, public
build certificate and stock CRC comparison are in `audit/surya-psi-experiment*`
and `audit/surya-stock-vs-psi-experiment-crcs.tsv`. The experimental
`module_layout` CRC `0x54464ef1` differs from both stock `0x6968ee15` and
baseline `0x984aa0ed`. Across 2,689 stock import entries, 1,414 candidate
CRC values changed relative to the baseline, but the aggregate match/
mismatch/absent classes remain 1,152/1,468/69. The two builds use separate
certificates and source worktree had five pre-existing modifications in
disabled NVMe/target drivers; this limits reproducibility claims. The build
does **not** establish running lmkd/PSI behavior or module compatibility.
No defconfig change was made based only on this experiment; more runtime and
ABI evidence is needed before adopting it. Never flash this output.

### Paired PSI and delay-accounting CRC experiments

Two further incremental `vmlinux` builds used the same output tree, toolchain
and experimental signing key, with LMK disabled in both. One enabled only
`TASK_DELAY_ACCT` (delay-only); the other enabled only `PSI` (psi-only).
Comparison with the earlier both-enabled experiment shows that changing only
PSI changes 7,851 of 11,519 common exported-symbol CRCs; changing only
TASK_DELAY_ACCT changes 7,851 of 11,518 common exported-symbol CRCs. The
`module_layout` CRCs are `0xdf7efddd` and `0xb1cb1826`, respectively; neither
matches stock `0x6968ee15`. Against the 2,689 stock import entries, each
variant has the same 1,152 match / 1,468 mismatch / 69 absent classification
as baseline. Matching counts do not mean the candidate CRC values are
identical.

Logs, exact configs, each generated Module.symvers and stock comparisons are
`audit/surya-psi-single-option-build.log`, `audit/surya-{delay-only,psi-only}*`
and `audit/surya-stock-vs-{delay-only,psi-only}-crcs.tsv`. Builds completed
with warnings. Both code paths add fields to candidate `task_struct` under
their respective config guards; genksyms dependency propagation is a plausible
explanation for widespread changes, not a proven reconstruction of the stock
ABI. These are build/CRC observations, not a runtime test or justification to
load the stock modules or flash an image. The baseline comparison is not a
single-variable control because the baseline also has LMK enabled.

### Build candidate modules from the available tree

The user confirmed that no additional matching stock kernel/module source is
available. Instead of requiring it, we built `Image.gz-dtb modules` from this
tree with Proton Clang and the original `vendor/sdmsteppe-perf_defconfig`
(byte-for-byte identical to `audit/surya-candidate.config`). The incremental
build finished with exit 0 and warnings (`audit/surya-candidate-modules-build.log`).
Ten `.ko` files were built; `modules.order` and `modules.builtin` are recorded
under `audit/surya-candidate-modules.*`. The five pre-existing changes under
NVMe/target remained present; those configs are disabled, so this is a
reproducibility caveat, not a completely clean worktree.

`make modules` produced **unsigned** files despite `CONFIG_MODULE_SIG_ALL=y`:
this tree's signing command runs during `modules_install`. For a non-deployment
test, copies were signed manually in `/tmp` with the *same build's* private
key, never stored in Git. All ten signatures verify against that build's
public certificate (`audit/surya-candidate-modules-signature.tsv`); the exact
DER certificate occurs once in its vmlinux file. OpenSSL `-noverify` checks
signature integrity, not a runtime load. All 523 version entries across those
ten modules match that build's `Module.symvers`, which includes vmlinux and
module exports (`audit/surya-candidate-modules-vs-kernel-crcs.tsv`). This
does not establish dependency ordering, driver behavior, firmware availability
or compatibility with MIUI. The key is ephemeral: a future build's key and
its modules must be handled as a matching set. No signing enforcement was
disabled.

Of the 39 names in stock `modules.load`, only `exfat.ko`, `mpq-adapter.ko`,
`mpq-dmx-hw-plugin.ko`, and `rdbg.ko` match the ten candidate module basenames;
none of the other 35 matches a candidate `modules.builtin` basename. Complete
name comparison is in `audit/surya-stock-module-name-coverage.tsv`. This is
name matching only: it does **not** prove the four behave identically or rule
out differently named built-in functionality. The candidate tree search did
not find stock `audio_apr` or `qca_cld3_wlan` Makefile/Kconfig definitions,
but this is not a complete functional equivalence analysis. Comparing stock
imports to the candidate's combined vmlinux/module `Module.symvers` yields
1,167 matches, 1,469 mismatches and 53 missing entries; this differs from
the earlier vmlinux-only comparison because module exports are now included.
All stock modules still fail the candidate `module_layout` check and their
signatures fail against this build's key. Do not replace modules in the ROM or
flash this image on the basis of this static build.

### Explicit stock init module requests and WLAN evidence

`scripts/audit-init-module-coverage.py` checks only explicit `insmod` and the
specific `vendor_modprobe -a -d /vendor/lib/modules` form in the imported
`init.target.rc`. `audit/surya-init-candidate-module-coverage.tsv` records 31
requests (30 unique names): 28 audio requests in `early-init` including a
duplicate, and three `insmod` requests in `on boot` for WLAN, exfat and
mi_memory. Only exfat has the same basename in the ten built candidate
modules; none of the other requested names matches `modules.order` or
`modules.builtin`. This does not resolve aliases, imports, dependency closure
or differently named built-ins and does not prove functional equivalence.
Two parser tests cover comments, duplicates and ignored forms.

The stock base record corresponding to extracted index 11 contains
`qcom,icnss@18800000` with compatible `qcom,icnss` and WLAN properties; the
`bt_wcn3990` node with `qca,wcn3990` describes Bluetooth, and must not be used
as evidence of a WLAN driver binding. The candidate has ICNSS built in but
stock init explicitly inserts `qca_cld3_wlan.ko`; ICNSS alone is not shown
to replace that WLAN host driver. Candidate MAC80211 is disabled, and the
existing ath10k transport options do not establish a drop-in replacement.
See `audit/surya-wlan-init-static.log`. Runtime board selection, firmware
requirements and Wi-Fi behavior remain unverified.

### ExFAT static spot-check

The built candidate and stock `exfat.ko` share the `.modinfo` alias `fs-exfat`,
name and description. Both contain selected `.rodata` literals for `codepage`,
`iocharset`, `namecase`, the three `errors` modes and `discard`; paths and
SHA-256 values are in `audit/surya-exfat-static-comparison.log`. This is only a
static spot-check of literals, not a mount test, proof of equivalent option
parsing or data safety, or authorization to replace the ROM's module. The
candidate module must be signed with its matching build's key before use; the
signed copy used in this analysis was temporary and is not a deployment artifact.

### Stock static usermode-helper alignment

The dump's ikconfig specifies `CONFIG_STATIC_USERMODEHELPER=y` and an empty
`CONFIG_STATIC_USERMODEHELPER_PATH`. The candidate implementation assigns
that path in `kernel/umh.c` and returns without launching a program when it is
empty. This includes the kernel's `request_module` path (`kernel/kmod.c`); it
does **not** prevent Android init from explicitly starting its own modprobe
command. Both stock and candidate configs have firmware-loader user-helper
options enabled; these settings alone do not determine runtime behavior.

An isolated configuration build followed by a defconfig build both succeeded
for `Image.gz-dtb modules` with warnings. The generated config from the edited
defconfig equals the experimental config; the 11,588 common vmlinux/module
exports have identical CRCs to the immediately preceding baseline build (no
added or removed entries), with `module_layout=0x984aa0ed`. Stock module
imports still have 1,167 matches, 1,469 mismatches and 53 absent in the
combined candidate symvers. The current stock comparison contains 241 textual
config differences. Exact outputs: `audit/surya-umh-experiment*`,
`audit/surya-umh-defconfig*`, `audit/surya-current-candidate.config`,
`audit/surya-current-stock-config-diff.tsv` and
`audit/surya-stock-vs-umh-defconfig-crcs.tsv`. Earlier 243-difference artifacts
are historical, not overwritten.

This matches the stock config and candidate source's helper semantics; it
does not prove the stock kernel's implementation is identical, validate
firmware or automatic module-loading paths, or imply boot safety. The stock
audio and WLAN module, signing, DT and encryption blockers remain. The same
five pre-existing modifications in disabled NVMe/target drivers were present
during the build; runtime remains untested.

### Why DEBUG_FS cannot be aligned by a defconfig toggle

Stock ikconfig records `TRACING=y`, `FTRACE=y`, `EVENT_TRACING=y` and
`DEBUG_FS=n`. The candidate records tracing enabled as well but
`DEBUG_FS=y`. In a temporary copy of the generated candidate config, setting
`DEBUG_FS=n` and running `olddefconfig` restored `DEBUG_FS=y`: candidate
`kernel/trace/Kconfig` has `TRACING` select `DEBUG_FS`. This is a concrete
Kconfig difference, not evidence that stock tracing is disabled.

Candidate `tracing_init_dentry()` also calls `debugfs_create_automount`;
the `!CONFIG_DEBUG_FS` stub returns `ERR_PTR(-ENODEV)` while that caller only
checks for a null return. The forced configuration cannot reach that path as
currently configured, and this static observation alone is not a runtime bug
report. Removing the select without porting and validating tracing/debugfs
behavior would create a new, untested configuration and could break tracing.
No Kconfig change was made. Evidence and commands are recorded in
`audit/surya-debugfs-tracing-static.log`; actual stock implementation and
runtime behavior remain unknown.

### Batched stock config alignment

The user requested that supported adjustments be made together. The following
values are `y` in the imported stock ikconfig and have been enabled together
in `vendor/sdmsteppe-perf_defconfig`: `BPF_JIT`, `BPF_JIT_ALWAYS_ON`,
`NETFILTER_XT_TARGET_DSCP`, `UTS_NS`, `VETH`, `INPUT_JOYSTICK`,
`JOYSTICK_XPAD`, `USB_CONFIGFS_F_UAC2`, and `USB_CONFIGFS_F_UVC`. The
generated config confirms all nine are enabled. In particular, always-on JIT
is a security and behavior choice matching the named stock setting, not proof
that this older tree has the same BPF ABI or JIT implementation as stock.

A seven-option exploratory build and a final nine-option `Image.gz-dtb modules`
build both completed with warnings. The final build and complete generated
config are recorded in `audit/surya-batch-defconfig-build.log` and
`audit/surya-batch-candidate.config`. The comparison with stock is
`audit/surya-batch-stock-config-diff.tsv`: 205 textual differences remain,
including unavailable/renamed options. Of 11,588 vmlinux/module exports shared
with the previous baseline, zero CRCs changed; seven exports were added.
`module_layout` remains `0x984aa0ed` versus stock `0x6968ee15`, and
`audit/surya-stock-vs-batch-module-crcs.tsv` still records 1,469 mismatches,
1,167 matches and 53 absent among stock import entries. No stock modules were
loaded or re-signed and no runtime, USB, joystick or BPF behavior was tested.
The same five pre-existing NVMe/target modifications remained in the worktree;
the related config is disabled. A successful build is **not** proof of boot
or data safety.
