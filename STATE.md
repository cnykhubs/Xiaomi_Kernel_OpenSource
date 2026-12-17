# Status kerja: kompatibilitas Surya MIUI 14

Target: dump `V14.0.1.0.SJGMIXM` dari https://gitlab.com/Android-Dumps/poco/surya, defconfig `vendor/sdmsteppe-perf_defconfig`, Proton Clang. Jangan format userdata. Status ini tidak menyatakan kernel aman diflash.

## Checklist

- [done] Pastikan identitas dump, fstab, konfigurasi sebagian, daftar modul dan metadata boot; bukti ada di `Documentation/miui14-surya-v14.0.1-stock-audit.md`.
- [done] Samakan opsi DM snapshot/BOW, ext4 ACL, zram writeback dan module force-unload yang didukung source dengan konfigurasi stock; generasi konfigurasi berhasil.
- [doing] Build Proton Clang: build kedua gagal QRD duplicate labels; sesudah adaptasi label build ketiga berhasil mengompilasi QRD DTB tetapi gagal link vmlinux (CRC `gsi_write_channel_scratch` tidak dihasilkan, relokasi gagal). Genksyms sekarang menghasilkan CRC setelah deklarasi packed dipindah ke akhir union; build keempat melewati error CRC, tetapi gagal pada relokasi SELinux `.bss.rtic`; CRC modul stock belum diketahui.
- [todo] Bandingkan seluruh konfigurasi stock dan kandidat secara otomatis, bukan sampel.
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
- Build bersih pertama menghasilkan `audit/surya-config.log` dan `audit/surya-build.log`; gagal saat host tools: `/usr/bin/ld: cannot find -lcrypto`. `HOSTLDFLAGS` tidak dipakai oleh link host satu file dalam `scripts/Makefile.host`; solusi `-L/tmp/kernel-deps/lib` pada `HOSTCC` melewati error tersebut. Build kedua selesai gagal pada DTC, lihat `audit/surya-build-2.log`. Build ketiga gagal link (exit 2), lihat `audit/surya-build-3.log`: genksyms tidak menghasilkan CRC gsi_write_channel_scratch; GNU ld juga melaporkan overflow/relokasi. Belum ada build sukses atau uji perangkat.

## Langkah berikutnya

Uji build setelah memindahkan RTIC BSS ke rentang kernel yang diinisialisasi: sebelumnya section diletakkan setelah debug sections di alamat nol dan di luar `_end`; build keempat gagal relokasi. Validasi layout, keamanan RTIC dan QRD DTB; CRC GSI belum dibandingkan stock. Label PM8009 diganti agar tidak bertabrakan dengan TLMM; referensi QRD tetap pada PM8009 sesuai `gpios`, tetapi kesesuaian stock dan perangkat belum terbukti.
