# Status kerja: kompatibilitas Surya MIUI 14

Target: dump `V14.0.1.0.SJGMIXM` dari https://gitlab.com/Android-Dumps/poco/surya, defconfig `vendor/sdmsteppe-perf_defconfig`, Proton Clang. Jangan format userdata. Status ini tidak menyatakan kernel aman diflash.

## Checklist

- [done] Pastikan identitas dump, fstab, konfigurasi sebagian, daftar modul dan metadata boot; bukti ada di `Documentation/miui14-surya-v14.0.1-stock-audit.md`.
- [done] Samakan opsi DM snapshot/BOW, ext4 ACL, zram writeback dan module force-unload yang didukung source dengan konfigurasi stock; generasi konfigurasi berhasil.
- [done] Build inkremental Proton Clang `Image.gz-dtb` berhasil (exit 0), log `audit/surya-build-5.log`; beberapa warning DTC tetap ada. Ini bukan bukti kompatibilitas atau keamanan flash.
- [doing] Bandingkan seluruh konfigurasi stock dan kandidat secara otomatis, bukan sampel.
- [todo] Audit dan cocokkan DTB/DTBO yang dipilih perangkat terhadap dump.
- [todo] Verifikasi sertifikat, vermagic, CRC simbol dan dependency modul stock terhadap kernel kandidat.
- [todo] Audit dan implementasikan kompatibilitas enkripsi `ice,wrappedkey`, keymaster, vold, fscrypt dan storage, termasuk data yang sudah ada.
- [todo] Audit ABI ARM64 tagged address, binderfs, fs-verity, incremental FS dan interface vibrator MIUI.
- [todo] Uji boot, unlock, driver, OTA dan suspend pada perangkat yang dapat dipulihkan; belum ada perangkat yang terhubung.

## Temuan dan batasan

- Dump yang benar berbeda dari audit historis V14.0.2. Fstab target menggunakan `fileencryption=ice,wrappedkey`; policy on-disk dan API stok belum diverifikasi.
- Source F2FS tidak mengenali opsi mount `inlinecrypt`; belum diketahui bagaimana fs_mgr ROM meneruskannya. Jangan tambahkan opsi no-op atau menurunkan enkripsi.
- ROM memuat modul audio dan WLAN stock; konfigurasi kandidat menegakkan signature dan MODVERSIONS. Identitas signer dan ABI modul belum dibandingkan.
- Source stock ikconfig bisa dilihat lewat fetch halaman, namun file lengkap dan biner stock belum tersedia lokal di workspace. Perbandingan 34 simbol hanyalah sampel.
- Build bersih pertama menghasilkan `audit/surya-config.log` dan `audit/surya-build.log`; gagal saat host tools: `/usr/bin/ld: cannot find -lcrypto`. `HOSTLDFLAGS` tidak dipakai oleh link host satu file dalam `scripts/Makefile.host`; solusi `-L/tmp/kernel-deps/lib` pada `HOSTCC` melewati error tersebut. Build kedua selesai gagal pada DTC, lihat `audit/surya-build-2.log`. Build ketiga gagal link (exit 2), lihat `audit/surya-build-3.log`: genksyms tidak menghasilkan CRC gsi_write_channel_scratch; GNU ld juga melaporkan overflow/relokasi. Build kelima berhasil: `/tmp/surya-miui-build/arch/arm64/boot/Image.gz-dtb`, SHA-256 `3f92990611ca849b46b2dcf1b8e82d67720b7ef56630d05a5bb193e6124edfd4`; bersifat sementara, belum diuji di perangkat. `_text < __bss_start = __bss_rtic_start < __bss_rtic_end < __bss_stop < _end` diperiksa dengan nm. Runtime RTIC belum teruji.

## Langkah berikutnya

Ambil ikconfig stock lengkap dari dump target dan jalankan scripts/compare-kconfig.py terhadap konfigurasi kandidat; jangan menganggap sampel sebagai diff lengkap. Setelah itu lanjutkan DT, modul, ABI dan enkripsi; perubahan RTIC/QRD dan CRC GSI memerlukan verifikasi perangkat serta stock.
