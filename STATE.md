# Status kerja: kompatibilitas Surya MIUI 14

Target: dump `V14.0.1.0.SJGMIXM` dari https://gitlab.com/Android-Dumps/poco/surya, defconfig `vendor/sdmsteppe-perf_defconfig`, Proton Clang. Jangan format userdata. Status ini tidak menyatakan kernel aman diflash.

## Checklist

- [done] Pastikan identitas dump, fstab, konfigurasi sebagian, daftar modul dan metadata boot; bukti ada di `Documentation/miui14-surya-v14.0.1-stock-audit.md`.
- [done] Samakan opsi DM snapshot/BOW, ext4 ACL, zram writeback dan module force-unload yang didukung source dengan konfigurasi stock; generasi konfigurasi berhasil.
- [doing] Build kernel dengan Proton Clang: build kedua menemukan error DTC duplicate label pada QRD, proses masih menyelesaikan job lain; adaptasi label kamera PM8009 untuk diuji ulang.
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
- Build bersih pertama menghasilkan `audit/surya-config.log` dan `audit/surya-build.log`; gagal saat host tools: `/usr/bin/ld: cannot find -lcrypto`. `HOSTLDFLAGS` tidak dipakai oleh link host satu file dalam `scripts/Makefile.host`; solusi `-L/tmp/kernel-deps/lib` pada `HOSTCC` melewati error tersebut. Build percobaan kedua masih berjalan sebagai PID 84237 saat diperiksa; output `audit/surya-build-2.log`, exit status belum diketahui. Belum ada build sukses atau uji perangkat.

## Langkah berikutnya

Proses terjadwal `build-kernel-surya-952f28e7` (PID 122971) menunggu PID 84237 selesai lalu menjalankan build inkremental dengan log `audit/surya-build-3.log` dan penanda `BUILD_EXIT`; jangan mulai build duplikat. Periksa hasil proses dan log setelah selesai, lalu validasi QRD DTB. Label PM8009 pada sdmmagpie-camera-sensor-qrd.dtsi diganti untuk menghindari tabrakan dengan TLMM; referensi QRD tetap ke pin PM8009 sesuai `gpios`. Perlu verifikasi DT stock dan uji perangkat.
