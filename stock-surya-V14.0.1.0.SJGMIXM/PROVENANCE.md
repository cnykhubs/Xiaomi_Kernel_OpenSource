# Selected stock reference files

Copied from the user-supplied GitHub directory at commit
`d98822856296828f2f2010396337d56d866a5154` in
`cnykhubs/Xiaomi_Kernel_OpenSource`. The copied `IMPORT-MANIFEST.txt` identifies
the upstream GitLab dump commit. These are extracted components, not the
original boot.img. No original full dtbo.img was found in the indicated root;
the source directory has extracted DTBO entries, not a verified complete image.

SHA-256:

```text
6843f0f98d3f7e3ba80e6458ad63b474868179dccb8e1b98b7b797750565ab13  boot/kernel
da50466ceabea7f49d9786497187b3f679c45296db7ed85d792a0eac5f780e83  boot/dtb.img
5ddd7341c344e2e49965bba77e5357df451d87415ff8c286f02eccc69ef094d0  boot/img_info
0aee72ed8b017fc05fd2783ab71c595d8eaac39f7b05761aedc78767ef19ad2c  bootRE/ikconfig
```

`scripts/extract-ikconfig boot/kernel` produces a byte-for-byte match to
`bootRE/ikconfig`. These hashes verify copied bytes, not the original ROM's
chain of authenticity. Stock components may be subject to redistribution terms.

One vendor module was copied from the same pinned reference commit solely for
ABI/signature auditing (not for installation):

```text
8a494fa1372706ccc4c1dc300ddbe93aeb18eff2f8439af76fbfe6670f1e7c87  vendor/lib/modules/audio_apr.ko
```

Stock fstab reference copied from the same pinned GitHub commit:

```text
da8654d14d99fa069227c317c11790977bd25f8eb68e560470f607f0587056ee  vendor/etc/fstab.default
```
