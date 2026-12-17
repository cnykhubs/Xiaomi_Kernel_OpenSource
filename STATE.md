# Status kerja: kompatibilitas Surya MIUI 14

Target: dump `V14.0.1.0.SJGMIXM` dari https://gitlab.com/Android-Dumps/poco/surya, defconfig `vendor/sdmsteppe-perf_defconfig`, Proton Clang. Jangan format userdata. Status ini tidak menyatakan kernel aman diflash.

## Checklist

- [done] Pastikan identitas dump, fstab, konfigurasi sebagian, daftar modul dan metadata boot; bukti ada di `Documentation/miui14-surya-v14.0.1-stock-audit.md`.
- [done] Samakan opsi DM snapshot/BOW, ext4 ACL, zram writeback dan module force-unload yang didukung source dengan konfigurasi stock; generasi konfigurasi berhasil.
- [done] Build inkremental Proton Clang `Image.gz-dtb` berhasil (exit 0), log `audit/surya-build-5.log`; beberapa warning DTC tetap ada. Ini bukan bukti kompatibilitas atau keamanan flash.
- [done] Diff config tekstual lengkap terkini: 205 perbedaan (19 nilai berbeda, 145 absent di kandidat, 41 absent di stock), bukti `audit/surya-batch-stock-config-diff.tsv`; diff sebelumnya 241 dan 243 tersimpan untuk histori.
- [done] Selaraskan STATIC_USERMODEHELPER=y dan path kosong dengan ikconfig stock; build image dan modul berhasil, 11.588 CRC ekspor sama dengan baseline build modul. Runtime dan dampak pemanggil helper belum diuji; tidak membuktikan kompatibilitas atau aman flash.
- [done] Batch selaras stock: BPF_JIT dan BPF_JIT_ALWAYS_ON, DSCP, UTS_NS, VETH, INPUT_JOYSTICK/XPAD dan USB_CONFIGFS_F_UAC2/UVC. Build Image.gz-dtb dan modul bersama berhasil; 11.588 CRC ekspor bersama tetap sama, tetapi semua modul stock masih mismatch module_layout. Runtime belum diuji.
- [blocked] Audit PSI dan LMK: build berpasangan mengisolasi perubahan PSI dan TASK_DELAY_ACCT, masing-masing mengubah 7.851 CRC dari 11.518/11.519 simbol bersama; tanpa runtime serta ABI stock, perubahan defconfig belum aman disimpulkan. Sebelumnya: lmkd dan build.prop stock dianalisis, build eksperimen PSI=y/TASK_DELAY_ACCT=y/LMK=n berhasil; 1.414 entri CRC berubah terhadap baseline, runtime PSI dan jalur lmkd belum diuji. Tidak ada perubahan defconfig sampai kompatibilitas/ABI diselesaikan. Penyelesaian semantik semua diff config tetap terhalang: nama/ketiadaan simbol tidak membuktikan ekuivalensi; kebutuhan userspace untuk PSI, BPF JIT, USB, haptic dan lainnya serta uji perangkat belum tersedia. Jangan aktif/nonaktifkan secara spekulatif.
- [blocked] DTB/DTBO: diff struktur byte diagnostik QRD/IDP lengkap di `audit/surya-*-experimental-fdt-diff.tsv`, tetapi output overlay hasil modifikasi eksperimental belum divalidasi terhadap bootloader dan DT terpilih belum diketahui. Perubahan phandle dapat muncul sebagai perbedaan palsu; uji perangkat dan semantic diff tetap terhalang.
- [blocked] Jalur pengganti modul: build 10 modul kandidat dan image berhasil; dari 31 permintaan eksplisit init stock hanya exfat memiliki nama modul kandidat yang sama, 30 lainnya tidak (termasuk 28 permintaan early-audio, ada duplikat). ICNSS built-in bukan bukti pengganti driver WLAN stock. Tanpa implementasi/pengujian runtime yang cocok, belum bisa mengganti sisanya. Kompatibilitas modul stock sendiri tetap terhalang: perbandingan stock vs candidate selesai, tetapi 39/39 `module_layout` CRC berbeda dan signer stock tidak dipercaya candidate build; signature stock valid dengan sertifikat publik stock. Perlu source/build modul dan kernel yang cocok, bukan force load. Bukti lengkap di `audit/` dan dokumentasi.
- [blocked] Enkripsi `ice,wrappedkey`: vold, service dan dua library cryptfshw stock telah dianalisis statis; jalur policy, parameter ioctl yang benar-benar dipakai dan kesesuaian runtime belum terbukti. Dibutuhkan detail runtime/perangkat dan source stock yang cocok; lihat `audit/surya-vold-encryption-static.log` dan `audit/surya-cryptfshw*-static.log`. Jangan melakukan perubahan spekulatif.
- [blocked] ABI tagged address, binderfs, fs-verity, incremental FS dan vibrator: perbedaan diketahui, tetapi implementasi/persyaratan userspace lengkap serta pengujian perangkat belum tersedia; lihat audit.
- [blocked] Uji boot, unlock, driver, OTA dan suspend: perangkat yang dapat dipulihkan dan backup belum tersedia.

## Temuan dan batasan

- Dump yang benar berbeda dari audit historis V14.0.2. Fstab target menggunakan `fileencryption=ice,wrappedkey`; policy on-disk dan API stok belum diverifikasi.
- Source F2FS tidak mengenali opsi mount `inlinecrypt`; belum diketahui bagaimana fs_mgr ROM meneruskannya. `reserve_root`, `resgid`, `fsync_mode=nobarrier` dan `discard` dikenali; `checkpoint=fs` adalah flag fs_mgr, bukan literal opsi mount F2FS. Kernel menerima `checkpoint=enable/disable`, tetapi protokol rollback ROM belum terbukti. Jangan tambahkan opsi no-op atau menurunkan enkripsi.
- `Image.gz-dtb` memakai `find` untuk semua DTB dalam output build, bukan `DTB_LIST`; output inkremental dapat memuat DTB lama/tidak relevan dan urutannya tidak ditentukan. Dump menyimpan kernel dan `dtb.img` sebagai komponen terpisah; payload kernel hasil dekompresi tidak memiliki magic FDT sama sekali, tetapi pilihan DT runtime belum diperiksa. Jangan kemas/flash hasil build ini.
- ROM memuat modul audio dan WLAN stock; signature stock valid terhadap sertifikat publik stock, tetapi key build kandidat berbeda dan seluruh 39 modul tidak cocok CRC `module_layout`; kandidat tidak cocok untuk stock modules.
- Subset stock telah diimpor pada commit `47370f03d`: ikconfig lengkap, 39 modul, boot dan DT/DTBO tersedia lokal. Manifest menyatakan tidak ada path terpilih yang hilang atau file terpilih di atas 100 MB; ini bukan dump penuh. Perbandingan 34 simbol terdahulu hanyalah sampel.
- Build bersih pertama menghasilkan `audit/surya-config.log` dan `audit/surya-build.log`; gagal saat host tools: `/usr/bin/ld: cannot find -lcrypto`. `HOSTLDFLAGS` tidak dipakai oleh link host satu file dalam `scripts/Makefile.host`; solusi `-L/tmp/kernel-deps/lib` pada `HOSTCC` melewati error tersebut. Build kedua selesai gagal pada DTC, lihat `audit/surya-build-2.log`. Build ketiga gagal link (exit 2), lihat `audit/surya-build-3.log`: genksyms tidak menghasilkan CRC gsi_write_channel_scratch; GNU ld juga melaporkan overflow/relokasi. Build kelima berhasil: `/tmp/surya-miui-build/arch/arm64/boot/Image.gz-dtb`, SHA-256 `3f92990611ca849b46b2dcf1b8e82d67720b7ef56630d05a5bb193e6124edfd4`; bersifat sementara dan sudah tidak tersedia di `/tmp` pada sesi saat ini; belum diuji di perangkat. `_text < __bss_start = __bss_rtic_start < __bss_rtic_end < __bss_stop < _end` diperiksa dengan nm. Runtime RTIC belum teruji.

## Langkah berikutnya

User menyatakan source stock tambahan tidak tersedia. Lanjutkan memakai source dan dump yang ada: evaluasi modul kandidat sebagai pengganti, detail vold/keymaster, dan DT; catat bukti yang tidak bisa diperoleh tanpa runtime. jangan mem-bypass signature/CRC. Jangan flash atau format data tanpa backup dan persetujuan.

- Pemulihan workspace sesi: HEAD diselaraskan secara mixed dengan branch remote tanpa mengubah berkas; lima file di direktori bernama `target` berbeda dari HEAD dan tetap tidak disentuh. Jangan sertakan perubahan tersebut dalam commit audit tanpa pemeriksaan.
- Tes `python3 -m unittest discover -s scripts/tests -v`: 3 lulus pada sesi audit ini.

- Workflow impor snapshot dump GitLab ke folder `stock-surya-V14.0.1.0.SJGMIXM/` pada branch ini menggantikan rencana repository terpisah. Job 49997269878 berhasil clone dump, tetapi membatalkan impor sebelum commit karena ada file melebihi batas 100 MB regular GitHub. Pengguna memilih subset audit yang muat dalam Git biasa, bukan Git LFS dan bukan mirror lengkap. Workflow dipersempit ke ikconfig, modul, DT, boot/fstab/init; berkas di atas 100 MB dicatat sebagai omitted dalam manifest. Job 49997965575 sukses dan menghasilkan commit `47370f03d` pada branch ini; subset sebesar 55 MB ada di workspace. Workflow menolak menimpa folder, memverifikasi commit sumber, dan tidak force-push. Panduan: `Documentation/surya-stock-mirror.md`.

- Config kandidat diregenerasi dengan Proton Clang 13 commit `9fb011b183fe7e69b04b873ef6533b4b077e3c5e`; config dan diff disimpan di `audit/`. Kandidat baru belum dibuktikan identik dengan config output build sebelumnya.

- `boot/kernel` stock satu gzip tanpa trailing bytes dan payload ARM64 tidak memiliki magic FDT (bukti `audit/surya-stock-gzip-payload.log`); `boot/dtb.img` mengandung 16 record FDT berurutan. Mencocokkan ID QRD/IDP bukan bukti pemilihan atau kompatibilitas. `audit/surya-dtbs-5.log` dan `audit/surya-stock-dt-comparison.log` merekam bukti/limitasi.

- Inventaris 39 modul stock: semuanya vermagic `4.14.190-perf-g9365b7d6fb08`, `module_layout` CRC `0x6968ee15`, signature PKCS#7 SHA-512 issuer dan serial sama, tanpa sertifikat dalam PKCS#7; data bukan verifikasi signature. Metadata kandidat sementara dan CSV ada di dokumentasi audit. Build kandidat untuk CRC selesai sukses (exit 0), log `audit/surya-abi-build.log`; `module_layout` kandidat 0x984aa0ed tidak cocok dengan stock. Lima file `target` modified tidak disentuh dan target config n.

- Sertifikat **publik** pada offset 29665024 dari kernel stock gzip terdekompresi SHA-256 DER `6e82206b05d6b7676b7245bda7c6960bf11de157ba036876459b9569d8500705`; 39/39 signature PKCS#7 stock diverifikasi dengannya (`audit/surya-stock-signature-verification.tsv`, tanpa verifikasi rantai trust), uji satu byte diubah gagal sebagaimana mestinya. Kandidat memakai sertifikat build berbeda; kompatibilitas trust dan CRC belum dipastikan.

- Perbandingan 2.689 entri CRC stock ke vmlinux kandidat: 1.152 cocok, 1.468 berbeda, 69 tidak ada di symvers (sebagian mungkin diekspor modul stock). Bukti `audit/surya-stock-vs-candidate-crcs.tsv`. Signer kandidat berbeda, 39 verifikasi gagal terhadap kunci kandidat; jangan force-load.

- String statis init stock mengandung pesan fallback `checkpoint=disable:[n]%` dan `wrappedkey`; parser kandidat hanya menerima `checkpoint=disable` atau `enable` persis. String tidak membuktikan jalur eksekusi. `PFK_WRAPPED_KEY_SUPPORTED` hanya ditemukan pada Kconfig dan defconfig lain dalam source yang ditelusuri; jangan anggap enable flag mengimplementasikan wrapped key. Bukti `audit/surya-userspace-static.log`.

- DT audit: overlay IDP stock berisi node Novatek dan AW8624; kandidat `touchscreen.dtsi`/`haptic.dtsi` memiliki sampel kompatibel/alamat/GPIO yang sama tetapi di-include `sdmmagpie-idp-overlay.dts`. DTB IDP dan QRD kandidat yang didekompilasi tidak mengandung dua compatible tersebut. Jangan anggap `Image.gz-dtb` memuat DTBO atau hardware bekerja. Pemilihan/apply overlay belum terbukti.

- Diagnostik fdtoverlay di `audit/surya-fdtoverlay-diagnostic.log` dan patch alat eksperimen: fallback pencocokan nama tanpa unit-address membuat fixup `qcom,dsi-display` salah memilih sibling `qcom,dsi-display@0`. Eksperimen exact-match berhasil keluar 0 untuk QRD/IDP; ini bukan bukti ekuivalensi bootloader, jangan flash hasil eksperimen.

- Diff FDT mentah eksperimental: IDP 5.752 dan QRD 5.704 entri perubahan node/properti, termasuk perbedaan akibat phandle; tidak setara 5.752/5.704 inkompatibilitas. Build DTBs ulang sukses, hash kandidat sama dengan audit sebelumnya; 8 unit test lulus.

- Import tambahan commit `4bf9770e2` dari dump asli: vold dan service cryptfshw; bukti strings/ELF dan sha256 di `audit/surya-vold-encryption-static.log`. Keberadaan string tidak membuktikan cabang runtime, format policy aktual, atau dekripsi.

- `libcryptfshwcommon.so` stock terimpor pada `3fc40cbf7`: simbol QSEECom create/update/wipe, ioctl dan string `/dev/icesdcc`, `/dev/qseecom`; keberadaan simbol/string tidak membuktikan jalur operasi wrapped key aktif atau kompatibilitas kernel.

- Audit payload stock: 35.305.488 byte ARM64 Image terdekompresi, tidak ada magic FDT mentah dalam payload; 11 unit test lulus. Ini tidak membuktikan format yang diperlukan bootloader atau DT runtime.

- Audit 69 entri CRC yang tidak ada pada candidate vmlinux: 63 memiliki nama ekspor pada modul stock dan provider tercatat pada modules.dep; 6 tanpa provider yang ditemukan di 39 modul stock (5 di mi_memory, 1 di wil6210). Kemudian 63/63 CRC import sesuai dengan `__crc_` absolut pada provider stock; ini bukan bukti modul stock bisa dimuat pada kandidat, karena module_layout dan signer tidak cocok. Bukti `audit/surya-candidate-missing-stock-providers.tsv` dan `audit/surya-stock-module-provider-crcs.tsv`; 15 unit test lulus.

- LMK bukti awal: `lmkd` stock memiliki jalur PSI, vmpressure, dan interface in-kernel, `ro.lmk.use_minfree_levels=true` pada vendor build.prop dan `ro.lmk.psi_complete_stall_ms=35` pada system build.prop. Runtime path belum terbukti; uji build konfigurasi selaras PSI/LMK stock secara terisolasi sebelum memutuskan perubahan defconfig. Lihat `audit/surya-lmkd-static.log`.

- Build terisolasi PSI/LMK selaras konfigurasi stock exit 0 tanpa ubah defconfig: `audit/surya-psi-experiment-build.log`, config/Module.symvers/diff CRC dan ringkasan. module_layout eksperimen `0x54464ef1`, stock `0x6968ee15`, baseline `0x984aa0ed`; 1.414 entri CRC berubah, kelas mismatch tetap 1.468/2.689. Ini bukan bukti runtime maupun kompatibilitas.

- Audit build berpasangan: pada LMK=n, menyalakan PSI saja relatif terhadap delay-only mengubah 7.851/11.519 CRC simbol bersama; menyalakan TASK_DELAY_ACCT saja relatif terhadap psi-only mengubah 7.851/11.518. Kedua `vmlinux` berhasil, `module_layout` tetap tidak cocok stock. Log/config/Module.symvers di `audit/surya-{psi,delay}*`; belum uji runtime.

- Pengguna menegaskan tidak memiliki source kernel/modul stock tambahan. Jangan meminta lagi; evaluasi opsi dari tree yang ada tanpa bypass CRC/signature dan tanpa mengklaim aman flash.

- Build `Image.gz-dtb modules` Proton dengan defconfig asli exit 0; 10 modul, 4 nama cocok 39 `modules.load` stock. `make modules` menghasilkan file belum signed; 10 salinan ditandatangani di /tmp dengan key build yang sama dan 10/10 signature diverifikasi; 523/523 CRC impor cocok `Module.symvers` build. Tidak ada binary/key privat yang disimpan. Kesamaan nama bukan bukti fungsi runtime; bukti `audit/surya-candidate-modules-*`, `audit/surya-stock-module-name-coverage.tsv`.

- Analisis statis init: 31 permintaan modul (30 nama unik), 28 pemanggilan modprobe audio early-init dan 3 insmod on boot; hanya exfat ada dengan basename sama di modul kandidat, sisanya tanpa basename sama pada build atau builtins. `qcom,icnss` pada stock base adalah node WLAN, sedangkan `qca,wcn3990` pada base adalah node Bluetooth; jangan samakan keduanya atau anggap ICNSS sebagai driver WLAN penuh. Bukti `audit/surya-init-candidate-module-coverage.tsv`, `audit/surya-wlan-init-static.log`; 17 unit test lulus.

- ExFAT stock dan salinan modul kandidat yang ditandatangani memiliki alias `fs-exfat` dan string opsi pilihan (codepage, iocharset, namecase, errors, discard) yang sama; `audit/surya-exfat-static-comparison.log`. Ini petunjuk implementasi, bukan bukti dukungan, kompatibilitas format on-disk, atau uji mount.

- STATIC_USERMODEHELPER stock y path kosong: tree kandidat dengan opsi tersebut tidak menjalankan `call_usermodehelper`, termasuk request_module lewat kernel; itu tidak melarang modprobe eksplisit oleh init. Defconfig diselaraskan dengan stock, build exit 0, 241 diff config tersisa; `audit/surya-umh-*`, `audit/surya-current-*`. Uji perangkat dan jalur driver tetap dibutuhkan.

- DEBUG_FS root-cause audit berdasarkan ikconfig stock: stock TRACING=y, DEBUG_FS=n; tree kandidat TRACING memilih DEBUG_FS secara wajib. Memaksa DEBUG_FS=n pada salinan config lalu `olddefconfig` mengembalikannya y. Source tracing juga memakai debugfs automount; jangan hapus `select` tanpa port/audit tracefs menyeluruh. Bukti `audit/surya-debugfs-tracing-static.log`.

- User meminta penyesuaian dikerjakan sekaligus, bukan satu per satu. Opsi batch berdasarkan nilai ikconfig stock diuji bersama; perubahan yang tidak didukung atau berisiko pada enkripsi tetap tidak direkayasa.

- Pengguna meminta kerjakan secara batch. Sembilan opsi yang ada di ikconfig stock diterapkan bersama dan dibuild Proton exit 0; config terkini `audit/surya-batch-candidate.config`, diff stock `audit/surya-batch-stock-config-diff.tsv`, modul ABI `audit/surya-stock-vs-batch-module-crcs.tsv`. 17 unit test lulus. Tidak ada bypass signature/CRC atau perubahan enkripsi.
