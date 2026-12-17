# Status port surya ke MIUI 14

**Belum siap di-flash.** Source, driver, ABI modul, layout flash dan toolchain
belum tervalidasi untuk MIUI 14. Tidak ada DTS/driver yang diubah. Branch
sumber tetap tidak diubah.

## Referensi dan versi

`stock-surya-V14.0.1.0.SJGMIXM/PROVENANCE.md` mencatat asal dan SHA-256
komponen terpilih dari direktori yang diberikan pengguna. Ini adalah komponen
hasil ekstraksi, bukan `boot.img` orisinal. `scripts/extract-ikconfig` pada
`boot/kernel` berhasil dan identik byte demi byte dengan `bootRE/ikconfig`.

Baris `Linux version` dari kernel gzip yang didekompresi:

```text
Linux version 4.14.190-perf-g9365b7d6fb08 (builder@non-pangu-pod-h3gst) (clang version 10.0.7 for Android NDK, GNU ld (binutils-2.27-bd24d23f) 2.27.0.20170315) #1 SMP PREEMPT Wed Feb 15 16:46:27 CST 2023
```

Source repo adalah 4.14.117. Perbedaan versi dan config tidak menunjukkan
bahwa menyalin beberapa opsi akan menjamin kompatibilitas. Referensi `img_info`
menunjukkan kernel gzip dan komponen `dtb.img` terpisah, tetapi metadata ini
masih perlu divalidasi terhadap boot image lengkap. DTB yang diekstrak disimpan
sebagai referensi; DTBO utuh tidak ditemukan pada direktori yang diberikan,
yang berisi overlay hasil ekstraksi. Jangan menganggapnya setara dtbo.img.

## Perbandingan config

Stock mengaktifkan `ARCH_SM6150` dan `ARCH_SDMMAGPIE`; di repo,
`vendor/sdmsteppe-perf_defconfig` adalah kandidat karena memiliki kedua opsi
tersebut, bukan bukti bahwa file ini defconfig asli surya. Sebagai pembanding,
`vendor/atoll-perf_defconfig` memakai `ARCH_ATOLL` dan `ARCH_SDMMAGPIE`.

Metode: `make O=/tmp/surya-config-check ARCH=arm64
vendor/sdmsteppe-perf_defconfig`, lalu `python3 scripts/diffconfig
/tmp/surya-config-check/.config stock-surya-V14.0.1.0.SJGMIXM/bootRE/ikconfig`.
Konfigurasi diresolusi dengan compiler host yang tersedia, bukan clang stok;
252 baris diff mencakup simbol yang hanya ada pada salah satu tree, nilai
berubah dan opsi turunan. Itu bukan jumlah opsi yang aman untuk disalin.
Perbedaan penting (kandidat -> stok):

* `BUILD_ARM64_APPENDED_DTB_IMAGE`: y -> n; `ANDROID_LOW_MEMORY_KILLER`:
  y -> n; `PSI`: n -> y; `DEBUG_FS` dan `DYNAMIC_DEBUG`: y -> n.
* `BPF_JIT`, `BLK_WBT`, `DM_SNAPSHOT`, `DM_BOW`, dan `ZRAM_WRITEBACK`:
  n -> y. Perubahan ini perlu pengujian dengan userspace stok.
* `EXT4_FS_ENCRYPTION`: y -> n, tetapi tree ini dan stok juga berbeda dalam
  implementasi inline encryption. Jangan menyimpulkan kompatibilitas enkripsi
  atau mengubahnya hanya berdasarkan satu simbol.
* Stok memiliki `ANDROID_BINDERFS`, `BLK_INLINE_ENCRYPTION`,
  `TOUCHSCREEN_NT36xxx_HOSTDL_SPI_J20C`, dan `AW8624_HAPTIC_J20C`; simbol
  Kconfig tersebut tidak ditemukan di source awal. Binderfs kemudian diport
  secara eksperimental; opsi lain masih tidak tersedia. Kandidat memakai varian
  touchscreen dan haptic berbeda. Ini potensi ketidakcocokan substantif,
  bukan sekadar perbedaan config.
* Kedua config mengaktifkan `MODVERSIONS`, `MODULE_SIG_FORCE`, dan
  `MODULE_SIG_ALL`. Menyamakan flag **tidak** menyamakan CRC ABI atau kunci
  signing; modul vendor stok dapat ditolak, sekalipun kernel berhasil boot.

## Defconfig eksperimental

`vendor/surya-miui14_defconfig` disalin dari kandidat sdmsteppe-perf dan hanya
menyesuaikan subset opsi umum yang ada di source ini: DTB appended off,
LMK lama off, dynamic debug off, PSI, task delay accounting, BPF JIT,
writeback throttling, dm snapshot/BOW, dan zram writeback on. File config hasil
`make` berhasil dihasilkan secara lokal; perbandingan dengan stock tersisa 233
baris. `DEBUG_FS` tetap y pada config hasil resolusi karena dipilih dependensi;
tidak dipaksa mati. Konfigurasi ini telah menghasilkan Image.gz dalam build Actions, tetapi belum diuji di perangkat.
Tidak ada penghapusan/perubahan DTS, driver atau fitur enkripsi dilakukan.

## Workflow dan keterbatasan

`Experimental kernel build (not flashable)` menggunakan defconfig eksperimental
sebagai default, Proton clang 13 dan binutils AOSP 2.27. Ini bukan clang
stok 10.0.7 dan kompatibilitas runtime belum terbukti. Workflow hanya
membangun Image.gz, tidak membangun DTB/DTBO; ZIP AnyKernel3 yang dihasilkan
sengaja menolak instalasi. Tidak menyertakan DTB dalam ZIP tidak membuktikan
DTB stok tetap utuh. Perlu validasi partisi, AVB, DTB/DTBO, modul, ramdisk dan
format boot sebelum membuat installer yang dapat mem-flash.

Workflow `Mirror selected stock boot images` sebelumnya gagal dengan `HTTP
Error 429: Too Many Requests` dari GitLab, bahkan setelah retry. Referensi di
atas diambil dari direktori GitHub yang diberikan pengguna, bukan klaim bahwa
workflow mirror GitLab sudah berhasil.

## Risiko

* Kamera, fingerprint, dan sensor: driver/HAL, firmware, modul serta DT dapat
  berbeda. Touchscreen dan haptic stok memiliki simbol J20C yang tidak ada.
* Charging/thermal: driver dan DT tidak tervalidasi; kerusakan atau kondisi
  termal tidak aman mungkin terjadi.
* Boot, data dan keamanan: perbedaan versi kernel, ABI dan tanda tangan modul,
  binderfs, enkripsi, AVB serta layout boot dapat menyebabkan bootloop, gagal
  dekripsi atau kehilangan data. Jangan flash artefak eksperimental.

## Lanjutan build dan batas keamanan

Sampel `audio_apr.ko` stok (SHA-256
`8a494fa1372706ccc4c1dc300ddbe93aeb18eff2f8439af76fbfe6670f1e7c87`)
memuat `vermagic=4.14.190-perf-g9365b7d6fb08 SMP preempt mod_unload
modversions aarch64` dan memiliki trailer tanda tangan modul. Source ini
4.14.117. Mengubah LOCALVERSION tidak dapat mengubah angka sublevel 117, dan
memalsukan nomor versi tidak menjamin CRC `MODVERSIONS`, ABI atau kunci tanda
tangan modul. Karena itu nomor versi tidak dipalsukan.

Binderfs, inline encryption dan driver J20C tidak dapat diimplementasikan hanya
dengan menambah opsi config: kode Kconfig semula tidak ada di tree. Binderfs
kemudian diport secara eksperimental seperti dijelaskan di bawah.
Inline encryption yang salah berisiko merusak atau membuat data FBE tak dapat
diakses. Sampai port lengkap dan validasi tersedia, installer tetap dinonaktifkan.

Build dicoba melalui workflow dengan Proton Clang dari commit
`9fb011b183fe7e69b04b873ef6533b4b077e3c5e`; workflow berjalan saat di-push.
Mesin lokal tidak memiliki clang, bc, header OpenSSL maupun cross compiler;
`apt-get update` gagal mengakses deb.debian.org. Hasil build Actions harus
dilihat dari run aktual, tidak diasumsikan sukses.

Build run 50046561546 gagal dengan pesan asli:
`Cannot use CONFIG_CC_STACKPROTECTOR_STRONG: -fstack-protector-strong not supported by compiler`.
Diagnosis: uji compiler tersembunyi gagal karena clang menjalankan assembler
host `as` untuk target arm64 (`as: unrecognized option '-EL'`), bukan karena
opsi stack protector tidak didukung. Makefile hanya memberi `--prefix=` berupa
direktori, sehingga clang memilih assembler tanpa prefix. Makefile kini
menyertakan prefix CROSS_COMPILE pada argumen itu; uji assembler minimal
berhasil dengan `aarch64-linux-gnu-as`. Proteksi stack tidak dimatikan.

Build lokal dengan Proton selanjutnya mencapai host DTC dan gagal:
`multiple definition of 'yylloc'; ... dtc-lexer.lex.o ... first defined here`.
GCC host modern memakai `-fno-common`; lexer dan parser sama-sama mendefinisikan
simbol. Lexer `.l` dan salinan shipped sekarang mendeklarasikannya `extern`,
sementara parser tetap menjadi definisi tunggal. Ini hanya alat build host,
bukan perubahan DTS.

Template AnyKernel3 mencantumkan device `surya` dan `surya_in`, mengemas DTB
referensi stok, dan tidak menyertakan image DTBO. Instalasi tetap sengaja
ditolak sebelum fungsi patch/flash dipanggil: deteksi device bukan bukti ABI,
FBE, format boot, atau keamanan data sudah benar. Tidak ada `dtbo.img` utuh
yang direkonstruksi dari overlay.

### Rencana tes setelah blocker diselesaikan

Jangan tes image saat ini. Backup `boot` dan `dtbo` dari perangkat/firmware
yang benar sebelum eksperimen; verifikasi nama partisi dan checksum. Bila akses
root/recovery tersedia, baca partisi tersebut ke file dan salin keluar dari HP;
jangan gunakan perintah tulis. Pastikan firmware cocok dan cara pemulihan
tersedia. Setelah image boot sementara yang valid dan kompatibel tersedia,
verifikasi apakah bootloader perangkat mendukung `fastboot boot <boot.img>`;
itu memerlukan boot image lengkap, bukan `Image.gz` atau ZIP AnyKernel. Bahkan
boot sementara masih dapat memodifikasi/migrasi data lewat Android dan bukan
jaminan aman: gunakan backup teruji, dan jangan lanjut bila enkripsi atau
pemulihan tidak pasti. Periksa log boot, modul, kamera, fingerprint, sensor,
charging dan temperatur sebelum mempertimbangkan tindakan permanen.

Build Actions 50047335275 melewati DTC tetapi gagal saat link, di antaranya:
`drivers/platform/msm/gsi/gsi.o:(___ksymtab+gsi_stop_db_channel+0x8): dangerous relocation: unsupported relocation`.
Log juga tersimpan sebagai artifact `kernel-build-log` pada run itu. Mengingat
kernel ini memakai link relocatable dan Proton menyertakan binutils 2.36.1,
workflow berikutnya mencoba binutils AOSP yang dibundel pada commit
`5e030eafe024784a73cdf47e6936ac0dbfc763dc` dari
`LineageOS/android_prebuilts_gcc_linux-x86_aarch64_aarch64-linux-android-4.9`.
`ld --version` toolchain ini melaporkan `binutils-2.27-bd24d23f`, sesuai string
toolchain stok. Ini percobaan diagnosis, belum bukti error sudah selesai;
KASLR dan MODVERSIONS tidak dimatikan untuk menyembunyikan error.

## Hasil build yang terverifikasi

Run [50050180540](https://github.com/cnykhubs/Xiaomi_Kernel_OpenSource/actions/runs/50050180540)
pada commit `ad8437ad0979ed156b0749cb6b9cecb4c9d61f9c` selesai **success**:
`make ... Image.gz` berhasil, kemudian artifact
`experimental-kernel-not-flashable` dan `kernel-build-log` diunggah. Toolchain
adalah Proton Clang 13 commit `9fb011b183fe7e69b04b873ef6533b4b077e3c5e`
dan AOSP binutils 2.27 commit `5e030eafe024784a73cdf47e6936ac0dbfc763dc`.
Ini build kernel Image.gz, bukan bukti build semua modul atau uji boot.
Artifact Actions dapat kedaluwarsa; ZIP berisi DTB stok referensi dan skrip
pemeriksaan device, tetapi sengaja menolak instalasi dan tidak memuat DTBO.

Kendala yang belum terpecahkan: port binderfs belum divalidasi saat runtime;
inline encryption dan driver touchscreen/haptic J20C belum diport; kompatibilitas
modul vendor juga belum terbukti. Build yang sukses tidak menyelesaikan kendala tersebut. Port
enkripsi dan pengujian image yang belum kompatibel dapat merusak/mengunci
data; tidak aman menghasilkan installer fungsional atau menyarankan fastboot
boot sekarang. Perubahan kode perangkat, signing, dan kompatibilitas firmware
memerlukan audit dan uji dengan data cadangan yang sudah diverifikasi.

## Port binderfs eksperimental

Binderfs dan integrasi binder diambil dari source 4.14.246
`LineageOS/android_kernel_xiaomi_surya` commit
`1e8108ad1ad01d73738f49fe287dd521370fec73`, bukan diklaim sebagai source
stok Xiaomi 4.14.190. File `binder.c`, `binder_internal.h`, `binderfs.c`,
`binderfs.h` UAPI serta definisi Kconfig/Makefile diambil sebagai satu set;
makro `DEFINE_SHOW_ATTRIBUTE` dan `BINDERFS_SUPER_MAGIC` ditambahkan sebagai
dependensi. `binder_alloc.c` tidak diganti karena perbedaannya bukan bagian
yang diperlukan untuk referensi fungsi binderfs yang diperiksa. Perubahan
`binder.c` juga membawa perbedaan binder lain dari tree tersebut; bukan sekadar
menambahkan sebuah flag, dan memerlukan audit keamanan serta runtime. Config
`CONFIG_ANDROID_BINDERFS=y` berhasil diresolusi Kconfig. Build `Image.gz` pada
commit `49db22cc0880f2258aa9e9740b4ef9e620ec2905` berhasil di
[run 50066395129](https://github.com/cnykhubs/Xiaomi_Kernel_OpenSource/actions/runs/50066395129).
Hasil ini belum membuktikan kompatibilitas atau keamanan runtime. FBE belum diport,
installer tetap dinonaktifkan.

## Audit ABI modul berikutnya

Sampel `audio_apr.ko` (41 CRC pada section `__versions`) disalin untuk
pemeriksaan saja, bukan instalasi. `tools/surya-audit/compare-modversions.py`
mengekstrak vermagic dan membandingkan CRC tiap simbol yang diimpor dengan
`Module.symvers` dari build. Workflow menulis `module-abi-report.txt` dan
menyertakan dump simbol serta `kernel.release` sebagai artifact diagnostik.
Uji lokal menggunakan data CRC sintetis untuk menguji parser, bukan membuktikan
kecocokan ABI. Perbandingan mencakup satu modul saja; CRC sama pun tidak
membuktikan kompatibilitas lengkap, konfigurasi perangkat, atau tanda tangan.

Port inline encryption rujukan LineageOS commit
`bf54c9e71d7f9a77d3c0d81a53dc0b760d68d3bc` menyentuh 60 file (4.694 penambahan,
141 penghapusan) di block, device mapper, UFS, fscrypt, F2FS, dan ext4. Tree
ini juga memiliki jalur ICE/PFK lama yang aktif. Memasukkan patch sebesar itu
sebagai perubahan kecil tanpa audit coexistence dan uji data dapat merusak data
terenkripsi; perubahan FBE belum diterapkan dan installer tetap diblokir.

Run 50067360886 berhasil membangun Image.gz dengan binderfs, namun step audit
ABI berakhir exit 1 sebelum menulis ringkasan/packing. Penyebab yang dapat
dibuktikan dari workflow: shell Actions memakai `-e` dan skrip audit sengaja
mengembalikan 1 untuk ketidakcocokan, sehingga `status=$?` tidak tercapai.
Workflow sekarang menonaktifkan `-e` sementara pada pemanggilan audit, lalu
melaporkan status sebagai diagnostik tanpa mengklaim modul kompatibel. Tidak
ada rincian audit run tersebut yang dapat diverifikasi dari anotasinya.

## Audit awal touchscreen dan haptic

Sebagai bukti terbatas, overlay hasil dekompilasi dari direktori referensi
`dtbodts/16_dtbdump_qcom,sdmmagpie-idp.dts` (Git blob
`2b7cbb7a8fbed4517f9534e5514dafefc00a28aa`) menyebut touchscreen
`novatek,NVT-ts-spi` dan haptic `awinic,aw8624_haptic`. Driver umum yang sudah
aktif di defconfig eksperimental memiliki string compatible tersebut, dan
membaca properti GPIO yang bersesuaian; driver touchscreen juga membaca
`swrst-n8-addr` dan `spi-rd-fast-addr`. Ini hanya menunjukkan kecocokan nama
node dan sebagian properti di satu overlay hasil ekstraksi. Tidak membuktikan
overlay itu benar-benar dipilih pada unit surya, tidak membuktikan firmware,
regulator, penanganan panel atau perilaku J20C cocok, dan tidak berarti driver
stok J20C sudah diport. Tidak ada DTS atau driver hardware diubah berdasarkan
pemeriksaan terbatas ini.

### Hasil audit aktual

[Run 50069979105](https://github.com/cnykhubs/Xiaomi_Kernel_OpenSource/actions/runs/50069979105)
(commit `6441cce5d0c9193ced512ce354940de0cb59a98d`) berhasil membangun
`Image.gz`, menjalankan audit, dan mengunggah artifact non-flashable.
Anotasi run menyatakan release build `4.14.117-perf-g6441cce5d`, sedangkan
vermagic modul stok dimulai `4.14.190-perf-g9365b7d6fb08`. Dari 41 CRC impor
`audio_apr.ko`, 27 cocok, **14 berbeda**, dan tidak ada yang hilang pada
dump simbol build. Ini membuktikan mismatch pada sampel tersebut; mengubah
LOCALVERSION saja tidak akan memperbaiki CRC. Laporan terperinci berada di
artifact `experimental-kernel-not-flashable` pada run itu. Hasil tidak otomatis
berlaku bagi semua modul lain, dan tanda tangan tidak diuji sebagai cocok.

## Audit lanjutan referensi dan DTBO

Commit referensi yang diberikan pengguna
`5e0a8dada006832d3c0511fdc7903c68474cad87` memang commit dasar source Android Q
branch ini, bukan source MIUI 14 baru. Pemeriksaan fragmen dump DTBO menunjukkan
`dtbo/00_kernel` dimulai dengan magic `d7b7ab1e`; file terakhir
`dtbo/32_dtbdump_RUMI.dtb` berawal FDT, memiliki data trailing, serta footer
AVB dan fingerprint stok. Fragmen tersebut bukan bukti bahwa tersedia
`dtbo.img` utuh dengan checksum asli. Sesuai permintaan, fragmen tidak dirakit
ulang dan ZIP tetap tidak menyentuh partisi DTBO.

Workflow `Inspect stock module ABI report` hanya membaca ulang artifact run
50069979105 untuk menampilkan nama 14 simbol CRC yang berbeda; ia tidak
mengubah file kernel atau melakukan flash. Hasilnya merupakan audit terhadap
satu modul dan tidak berarti seluruh modul vendor dapat digunakan.

Audit terperinci [run 50077064793](https://github.com/cnykhubs/Xiaomi_Kernel_OpenSource/actions/runs/50077064793)
menunjukkan CRC `module_layout` stok `6968ee15` berbeda dari build `da49e3ca`.
Simbol lain yang berbeda mencakup registrasi platform/rpmsg, alokasi memori,
dan pembacaan properti device tree. Ini bukan sekadar string vermagic: ABI
modul berbeda pada struktur inti juga. Jangan menonaktifkan pemeriksaan modul
atau memalsukan CRC untuk memaksa modul stok masuk.

Parser audit memiliki lima tes otomatis untuk membaca CRC modul stok, kasus
cocok/mismatch/missing, release yang berbeda, file ELF terpotong, dan entri
simbol duplikat yang bertentangan. Tes tersebut tidak menggantikan uji runtime.

Untuk membatasi hipotesis penyebab mismatch `module_layout`, dibandingkan
`include/linux/module.h` source awal dengan tree referensi LineageOS 4.14.246
commit `1e8108ad1ad01d73738f49fe287dd521370fec73`: referensi LineageOS
memiliki field `using_gplonly_symbols` pada `struct module` yang tidak ada di
tree ini. Itu **bukan bukti** bahwa field tersebut adalah satu-satunya penyebab
CRC stok berbeda, karena source stok 4.14.190 belum tersedia dan config,
header serta dependensi lain juga memengaruhi genksyms. Tidak ada field yang
ditambahkan atau CRC dipalsukan berdasarkan perbandingan ini.

Run [50077284002](https://github.com/cnykhubs/Xiaomi_Kernel_OpenSource/actions/runs/50077284002)
menjalankan kelima tes parser dan inspeksi artifact dengan sukses. Workflow
inspeksi mengambil artifact dari run yang dipin; artifact GitHub dapat
kedaluwarsa, jadi kegagalan unduh di kemudian hari bukan bukti CRC berubah.

## Audit lanjutan FBE dan modul

`git apply --check` terhadap patch referensi LineageOS inline encryption
`bf54c9e71d7f9a77d3c0d81a53dc0b760d68d3bc` gagal pada tree ini, di antaranya:

```text
error: patch failed: block/blk-core.c:35
error: drivers/md/dm-default-key.c: already exists in working directory
error: patch failed: drivers/scsi/ufs/ufshcd.c:1409
error: fs/crypto/keyring.c: No such file or directory
error: fs/crypto/keysetup.c: No such file or directory
error: patch failed: fs/f2fs/data.c:712
```

Ini diagnosis awal, bukan upaya patch parsial. Perbedaan fscrypt, F2FS, UFS,
dan `dm-default-key` harus dipahami bersama agar tidak merusak data FBE; patch
belum diterapkan. Workflow audit tambahan mengunduh empat modul referensi pada
commit GitHub yang dipin, memverifikasi SHA-256, lalu membandingkan CRC mereka
dengan `Module.symvers` build yang sudah ada tanpa mem-flash atau memasukkan
modul tambahan ke branch. Simbol yang tidak terdapat pada `Module.symvers`
build itu dapat juga disediakan modul lain: tidak boleh langsung disimpulkan
hilang dari keseluruhan sistem vendor.

Run audit tambahan 50078556171 gagal saat mengambil `mi_memory.ko` dengan
error asli `transform: short source buffer` dari `gh api` pada runner. Path
artifact build terbukti benar. Pengunduhan binari diganti menjadi `curl` ke
GitHub API dengan header raw; checksum tetap wajib cocok sebelum audit.

### Hasil audit empat modul tambahan

[Run 50078881485](https://github.com/cnykhubs/Xiaomi_Kernel_OpenSource/actions/runs/50078881485)
berhasil memverifikasi checksum unduhan dan membandingkan dengan
`Module.symvers` build `6441cce5d` (bukan build kernel baru):

| Modul | Jumlah | Cocok | CRC berbeda | Tidak ada pada symvers build |
| --- | ---: | ---: | ---: | ---: |
| `mi_memory.ko` | 31 | 8 | 18 | 5 |
| `exfat.ko` | 125 | 41 | 84 | 0 |
| `audio_platform.ko` | 122 | 47 | 75 | 0 |
| `qca_cld3_wlan.ko` | 409 | 200 | 209 | 0 |

Keempatnya menunjukkan mismatch `module_layout` yang sama seperti sampel
`audio_apr.ko`. Simbol yang tidak ada pada dump build bisa merupakan ekspor
modul lain dan belum dapat disebut hilang dari seluruh sistem. Laporan lengkap
tersedia sebagai artifact `extra-vendor-module-abi-reports`; kecocokan CRC
sebagian bukan bukti validasi tanda tangan atau runtime. Lima tes parser juga
lulus pada run tersebut. Tidak ada perubahan kode enkripsi atau flash dilakukan.

## Sertifikat modul vendor stok

Sertifikat X.509 publik ditemukan **di kernel stok hasil dekompresi** pada
offset `0x1c4a700`; sertifikat DER SHA-256-nya
`6e82206b05d6b7676b7245bda7c6960bf11de157ba036876459b9569d8500705`.
Subject/issuer `CN=Build time autogenerated kernel key`, serial
`4B29D6A09A1A4C42E6CE6C8B93CDF9F770BC1F66`. Ini adalah public certificate,
bukan private key. `openssl cms -verify -binary ... -noverify` menggunakan public
certificate tersebut **berhasil memverifikasi signature** lima sampel stok:
`audio_apr.ko`, `audio_platform.ko`, `mi_memory.ko`, `exfat.ko`, dan
`qca_cld3_wlan.ko`. `-noverify` berarti verifikasi signature dengan sertifikat
itu, bukan validasi rantai identitas firmware; sumber dump dan root-of-trust
perangkat belum diverifikasi secara independen.

Defconfig eksperimen sekarang menambahkan public certificate tersebut ke
`CONFIG_SYSTEM_TRUSTED_KEYS`, sambil mempertahankan `MODULE_SIG_FORCE=y` dan
`MODVERSIONS=y`. Ini secara sengaja mempercayai modul apa pun yang ditandatangani
dengan private key yang bersesuaian; ia menambah trust anchor dan bukan bukti
modul aman. Kernel masih mempercayai signing key build sendiri seperti mekanisme
bawaan Kbuild. Private key stok tidak tersedia atau diperlukan untuk memverifikasi
modul stok. `certs/Makefile` disesuaikan agar path sertifikat relatif diresolusi
terhadap source pada build `O=`. Skrip `verify-stock-signature.sh` memeriksa
bahwa sertifikat ada di kernel referensi dan signature audio valid; workflow
juga memeriksa sertifikat tertanam di Image hasil build. Kecocokan kriptografis
ini **tidak** memperbaiki 14 mismatch CRC `audio_apr.ko`, mismatch 4.14.117 vs
4.14.190, maupun FBE/driver. Installer tetap tidak dapat dipakai untuk flash.

Build [50080215516](https://github.com/cnykhubs/Xiaomi_Kernel_OpenSource/actions/runs/50080215516)
(commit `110275ed7003dfe34ff581eecab8236620aead07`) sukses menghasilkan
`Image.gz`, dan pemeriksaan CI menemukan tepat satu salinan DER sertifikat
stok di dalam image yang dihasilkan. Audit `audio_apr.ko` pada build itu tetap
menunjukkan 14 CRC berbeda dari 41; release build
`4.14.117-perf-g110275ed7` juga tetap berbeda. Artifact tetap non-flashable.

[Run 50081745615](https://github.com/cnykhubs/Xiaomi_Kernel_OpenSource/actions/runs/50081745615)
memverifikasi ulang signature keempat modul tambahan menggunakan sertifikat yang
sama, dan tes lokal pada payload audio yang diubah satu byte menghasilkan
`CMS Verification failure` (exit 4), seperti yang diharapkan. Ini pengujian
OpenSSL di host, **bukan** uji kernel keyring atau loader di perangkat.

## Pemeriksaan kebutuhan FBE dari fstab stok

`vendor/etc/fstab.default` dari dump yang dipin menunjukkan `/data` F2FS
memakai opsi mount `inlinecrypt` serta opsi fs_mgr `fileencryption=ice`,
`wrappedkey`, dan `formattable`. Ini adalah isi referensi stok, bukan bukti
keadaan HP pengguna. Khususnya, `formattable` memperkuat alasan bahwa bahkan
boot sementara tidak boleh dianggap read-only atau bebas risiko data.

Audit Kconfig lokal untuk defconfig saat ini menunjukkan `F2FS_FS`,
`F2FS_FS_ENCRYPTION`, dan `FS_ENCRYPTION` aktif, tetapi
`BLK_INLINE_ENCRYPTION` dan `FS_ENCRYPTION_INLINE_CRYPT` stok belum tersedia
pada tree/build. Dukungan wrapped key dan data terenkripsi yang sudah ada
juga belum divalidasi. Ini bukan kesimpulan bahwa sekadar menambahkan dua
simbol cukup: path blk-crypto/fscrypt/UFS/DM, firmware, keymaster dan perilaku
userspace harus cocok serta diuji secara aman.

`tools/surya-audit/check-fbe-readiness.py` hanya membaca fstab dan dua config;
ia mencetak blocker, tidak mengakses perangkat, dan tidak mensertifikasi
keamanan. Test memastikan fstab ambigu ditolak dan status tetap BLOCKED untuk
wrapped key meskipun pilihan config disamakan. Workflow audit membaca config
artifact build yang dipin; hasil bukan uji dekripsi atau kelayakan flash.

[Run 50084816209](https://github.com/cnykhubs/Xiaomi_Kernel_OpenSource/actions/runs/50084816209)
berhasil menjalankan lima tes audit dan menghasilkan `RESULT: BLOCKED` pada
config build 50080215516: dua opsi inline crypto stok tidak aktif/tersedia,
wrapped key dan kompatibilitas data terenkripsi belum teruji. Keberhasilan job
berarti pemeriksaan berjalan, **bukan** bahwa kernel aman untuk boot.

### Stock embedded headers: targeted ABI investigation

The checked-in stock `boot/kernel` contains a gzip-compressed Image with an
embedded IKHEADERS XZ tar stream at decompressed offset `0x1194718`. The stream
is 3,260,412 bytes, SHA-256
`05c8b3586cd51fe45dbadc1ceaaa3452716a1a050d5de29fc591f2e1c7247d8a`,
and has 8,567 tar entries. Its generated `utsrelease.h` identifies the stock
`4.14.190-perf-g9365b7d6fb08` release. This is evidence about the supplied dump,
not authentication of the firmware or a complete kernel source tree. Five tar
members are symlinks, including absolute targets: **do not blindly extract**.

Reproduce with Python 3.9+ (the output must not already exist):

```sh
python3 tools/surya-audit/test_extract_ikheaders.py -v
python3 tools/surya-audit/test_compare_stock_headers.py -v
python3 tools/surya-audit/extract-ikheaders.py \
  stock-surya-V14.0.1.0.SJGMIXM/boot/kernel /tmp/surya-headers-audit.tar.xz
python3 tools/surya-audit/compare-stock-headers.py \
  /tmp/surya-headers-audit.tar.xz /path/to/build/.config
```

The extractor writes only the identified compressed stream and does not unpack
its members. The comparison opens individual regular members, rejects links and
duplicates for those members, and must only be used on a trusted, verified
archive. With the locally generated candidate configuration, all 1,768 enabled
stock ikconfig values agree with the archive's generated autoconf definitions.
The selected `module`, `module_layout`, `modversion_info`, `kernel_param`,
`kernel_symbol`, `tracepoint`, and `device` struct bodies match local text after
comment removal and line trimming. The 14 CONFIG names directly present in
`struct module` also have matching stock/candidate values. This does **not**
compare preprocessed transitive types, compiler attributes, genksyms output,
actual layouts, or CRCs; it does not explain the observed module CRC mismatch.

A full brace-aware comparison finds that **`struct bio` differs**: stock has
`bi_crypt_context` under `CONFIG_BLK_INLINE_ENCRYPTION` and its default-key
field; the candidate has different PFK/default-key fields and lacks that stock
field. An earlier exploratory comparison that reported these bodies identical
was wrong: it stopped at the first nested `};`. This reinforces the existing
FBE blocker, but does not alone establish the cause of any particular module CRC.
The correct fix requires a coherent, reviewed encryption/storage implementation,
not copying an isolated structure or enabling a missing config flag. The build
run [50084815610](https://github.com/cnykhubs/Xiaomi_Kernel_OpenSource/actions/runs/50084815610)
also completed successfully; a successful build does not remove these blockers.
No flashable or safe-to-boot image is released, and the installer stays blocked.

#### Reference-tree header triage (not an FBE port)

The stock embedded headers also provide a way to evaluate a *candidate
reference*, not to reconstruct missing stock implementations. The following
comparison used eight files from `LineageOS/android_kernel_xiaomi_surya`,
commit `1e8108ad1ad01d73738f49fe287dd521370fec73` (4.14.246), obtained
through the GitHub contents API at that exact commit. After a simple comment
removal and per-line whitespace trim, these six headers have identical text to
the stock embedded headers:

- `include/linux/blk-crypto.h`, `include/linux/keyslot-manager.h`
- `include/linux/blk_types.h`, `include/linux/fscrypt.h`
- `include/linux/bio.h`, `include/crypto/ice.h`

`include/linux/blkdev.h` and `include/linux/module.h` differ. In particular,
stock `blkdev.h` contains `turbo_write_dev` under `CONFIG_UFSTW`, which is `y`
in the stock configuration; the reference header lacks this field. The
reference `struct module` has `using_gplonly_symbols`, absent in the stock
embedded header as well as this candidate source. Therefore blindly switching
to, or wholesale copying from, that reference could introduce other ABI and
storage mismatches. The reference remains useful for studying the broad
inline-encryption architecture, but **matching header text is not evidence of
matching C implementations, wrapped-key handling, binary layout, CRCs or safe
access to existing encrypted data**. The normalizer is a lexical heuristic,
not a C parser, and also ignores preprocessor evaluation.

Reproduce without modifying the source tree (requires authenticated `gh` and
`base64`):

```bash
set -o pipefail
ref=1e8108ad1ad01d73738f49fe287dd521370fec73
mkdir -p /tmp/surya-ref/include/{linux,crypto}
for p in include/linux/blk-crypto.h include/linux/keyslot-manager.h \
  include/linux/blk_types.h include/linux/blkdev.h include/linux/fscrypt.h \
  include/linux/bio.h include/crypto/ice.h include/linux/module.h; do
  gh api "repos/LineageOS/android_kernel_xiaomi_surya/contents/$p?ref=$ref" \
    --jq '.content' | base64 -d > "/tmp/surya-ref/$p" || exit 1
done
python3 tools/surya-audit/compare-reference-headers.py \
  /tmp/surya-headers-audit.tar.xz /tmp/surya-ref
python3 tools/surya-audit/test_compare_reference_headers.py -v
```

The storage patch remains unapplied: the previously recorded `git apply --check`
failure affects fscrypt, F2FS, block and UFS together. No safe data-preserving
implementation or on-device test has yet been established; do not boot the
candidate or treat this comparison as a readiness result.

### Reconstructing `module_layout` genksyms CRC (diagnostic)

Using the supplied stock IKHEADERS regular files, the candidate tree's complete
`kernel/module.c` translation unit, stock embedded autoconf, host GCC
preprocessing, and this tree's shipped `scripts/genksyms`, the reconstructed
stock `module_layout` CRC is `6968ee15`: exactly the imported CRC in stock
`audio_apr.ko`. With the candidate source headers and locally generated
candidate autoconf, the same method produces `da49e3ca`, the value in build
[50080215516](https://github.com/cnykhubs/Xiaomi_Kernel_OpenSource/actions/runs/50080215516).
The stock side is a **reconstruction using candidate module.c**, not the
unavailable stock module.c or stock build toolchain. For candidate generated
headers not present in the configured output directory, this diagnostic uses
the stock generated-header tree as a fallback; compare to actual build evidence
before interpreting it. Reproducing the two known CRCs supports the method for
this symbol but neither proves original build inputs nor full ABI compatibility.

The symtypes graph has 531 reachable references in the stock reconstruction and
539 in the candidate. Twenty-two shared referenced definitions differ,
including `thread_info`, `inode`, `super_block`, `cgroup_bpf`, `trace_event_call`,
and `dev_pm_info`; four references appear only on the stock graph and twelve
only on the candidate graph. Some entries are incomplete `UNKNOWN` types or
textual macro expansions, and the graph is a heuristic over genksyms dump
references, not an independent layout or causal proof for each changed type.
The result shows why comparing only the top-level `struct module` body cannot
resolve the discrepancy. It does not justify copying individual fields,
spoofing CRCs, or loading stock modules into the candidate.

Run locally with a previously extracted, hash-verified archive and a configured
candidate `O=` directory containing `include/generated/autoconf.h`:

```sh
python3 tools/surya-audit/test_audit_module_layout.py -v
python3 tools/surya-audit/audit-module-layout.py \
  /tmp/surya-headers-audit.tar.xz /path/to/configured/output --show-types
```

The tool creates an isolated temporary directory and copies only regular tar
members after validating paths, sizes and the pinned archive SHA-256; symlinks
are skipped. It does not touch or flash a phone. Workflow
`audit-module-layout.yml` additionally compares against the pinned build report;
a successful diagnostic would **not** mean the kernel is safe to boot.

The diagnostic workflow [50092039833](https://github.com/cnykhubs/Xiaomi_Kernel_OpenSource/actions/runs/50092039833)
passed: it regenerated autoconf from the pinned build config without changing
that config, reproduced both CRCs, checked the candidate against the pinned
build report, and uploaded its detailed type report. This validates that
specific diagnostic run, not the kernel's safety.

One local **preprocessor-only counterfactual** illustrates the limitation of
single-option fixes. Stock has `CONFIG_ARM64_SW_TTBR0_PAN=y`; the candidate
config used here does not. Adding only that define to a temporary copy of
candidate `autoconf.h` (not changing the repository or building a kernel)
made the `thread_info` symtypes text match the stock reconstruction, but the
simulated candidate CRC became `049b4cb9`, still not the stock `6968ee15`.
This is not a real kernel build, and it does not establish whether enabling the
option is safe or appropriate; it demonstrates that this single config change
alone does not reproduce the stock module CRC. Other observed type differences
and the independent FBE blocker remain.

#### Candidate config alignment: software TTBR0 PAN

The candidate defconfig now explicitly enables `CONFIG_ARM64_SW_TTBR0_PAN=y`,
matching the stock ikconfig. This is an existing arm64 security feature in the
Q source, not an imported driver or a change to FBE. It changes user-memory
access and the kernel ABI, and has **not** been runtime-tested on this device.
A local `defconfig` + `silentoldconfig` confirms the option resolves to `y`;
the module-layout reconstruction is `049b4cb9`, still different from stock
`6968ee15`. A full build and its module report must be checked separately. The
change must not be interpreted as resolving any storage, module, hardware, or
boot blocker; the installer remains deliberately disabled.

#### Module ABI reference triage and dependency paths

A second header screen examined eleven paths associated with the transitive
module-layout investigation. This uses the same simple comment-removal and
line-trimming heuristic as the earlier encryption header screen; it does not
prove identical preprocessor output or source implementations. Results, in
number of whole header texts matching the stock archive out of these eleven:

| Reference tree at pinned commit | Matching headers |
| --- | ---: |
| LineageOS surya `0eb6e1b55bf716318866b9aad99e893357dbf201` (18.1) | 7/11 |
| LineageOS surya `1e8108ad1ad01d73738f49fe287dd521370fec73` (19.1) | 6/11 |
| LineageOS surya `f0755bef30a9a411c225586ede67794396665ccb` (20) | 5/11 |
| LineageOS surya `068edb95794506f44242c83a0971c1e794828d07` (21) | 4/11 |
| Ardjlon surya `1cc1ca76dcd1ee4d5c2dc9394079ff12b775a42c` | 4/11 |
| ArrowOS-Devices surya `62e5abb62caa1f300c158f4f2d2b09920bc9cf63` | 5/11 |
| xiaomi-surya `557eb775fff7aadeb8e9e7ca46aae7e4c91086d4` | 5/11 |
| AOSPA surya `ffac37dec2e9b9f39279c722b5f20ad050936d7f` | 4/11 |
| HinohArata surya `d5fa98245924edd1235215598c38ea7f99ba97d3` | 3/11 |

This is a small, selected sample, **not a ranking of safety or proof of stock
source provenance**. In the 18.1 reference (its Makefile says 4.14.246),
`module.h`, `fs.h`, `blkdev.h` and `sched.h` still differ from stock. For
example, stock `sched.h` has `ravg.proc_load`, missing in that reference; the
reference also has the previously noted `struct module` GPL-symbol field and
lacks stock `CONFIG_UFSTW`'s queue field. Do not wholesale transplant it.

To reproduce the eleven-header screen for that reference:

```bash
set -o pipefail
ref=0eb6e1b55bf716318866b9aad99e893357dbf201
mkdir -p /tmp/surya-ref18/include/linux /tmp/surya-ref18/arch/arm64/include/asm
for p in include/linux/module.h include/linux/pm.h include/linux/cgroup-defs.h \
  include/linux/fs.h include/linux/cred.h include/linux/trace_events.h \
  include/linux/blk_types.h include/linux/fscrypt.h include/linux/blkdev.h \
  include/linux/sched.h arch/arm64/include/asm/thread_info.h; do
  gh api "repos/LineageOS/android_kernel_xiaomi_surya/contents/$p?ref=$ref" \
    --jq '.content' | base64 -d > "/tmp/surya-ref18/$p" || exit 1
done
python3 tools/surya-audit/compare-reference-headers.py \
  /tmp/surya-headers-audit.tar.xz /tmp/surya-ref18 --profile module-layout
```

`audit-module-layout.py --show-paths` now displays shortest *textual symtypes
reference* paths to differing shared definitions. For example it traces
`module_layout -> module -> trace_event_call -> perf_event -> task_struct ->
thread_info`. These paths help prioritize investigation but are not proof that
each type's change independently causes a CRC mismatch or unsafe execution.

The read-only FBE workflow now accepts a completed experimental build run ID
when manually dispatched, records that ID in its report, and otherwise retains
its pinned default. This allows the config of the new PAN-enabled build to be
audited rather than silently reusing an older artifact. A local audit of the
PAN-enabled *generated config* still reports `RESULT: BLOCKED` for the same
missing inline-crypto options and unvalidated wrapped-key/data compatibility;
this is not yet a report from the in-progress full build.

The module-layout workflow also accepts an explicitly selected completed build
run ID. It checks both reconstructed CRCs against that build's saved ABI report
rather than assuming the older candidate CRC, and includes reference paths in
the uploaded diagnostic. It deliberately fails rather than interpreting the
graph if the reconstruction does not match the selected evidence. This still
uses the current checkout's candidate translation unit/headers, so a changed
source tree may make the check fail for an older artifact; it cannot recreate
an arbitrary historic build automatically.

The PAN-enabled candidate build [50093009290](https://github.com/cnykhubs/Xiaomi_Kernel_OpenSource/actions/runs/50093009290)
completed successfully with the stock public module certificate embedded. Its
`audio_apr.ko` comparison remains **27 of 41 matching, 14 different, 0 missing**;
the build release is `4.14.117-perf-g7a6219198`, not the stock 4.14.190
release. Diagnostic [50095808551](https://github.com/cnykhubs/Xiaomi_Kernel_OpenSource/actions/runs/50095808551)
reconstructed stock `6968ee15` and PAN-enabled candidate `049b4cb9` and verified
both against that build's ABI report. FBE audit
[50095808481](https://github.com/cnykhubs/Xiaomi_Kernel_OpenSource/actions/runs/50095808481)
ran against the same build's saved config and reported `RESULT: BLOCKED`:
`BLK_INLINE_ENCRYPTION` and `FS_ENCRYPTION_INLINE_CRYPT` remain absent, and
wrapped-key/data compatibility is unvalidated. Successful CI means the checks
ran as intended, not that the candidate is safe. No phone test is authorized.

### FBE port prerequisites: v2/key management and legacy PFK

The incompatibility is broader than enabling two Kconfig symbols. In the stock
IKHEADERS, `include/uapi/linux/fscrypt.h` contains v2-policy, add/remove key
ioctl, and hardware-wrapped-key flag definitions. Stock headers also contain
inline-crypto, block-crypto, and keyslot raw-secret derivation interfaces. The
candidate lacks eight corresponding markers in the selected files (seven marker
checks refer to absent paths; `include/linux/fscrypt.h` exists but lacks its
selected marker). This is a **raw source-token inventory**: a missing file
or token in a selected path does not prove absence elsewhere, and a marker does
not establish an implemented or safe code path. It also does not tell us which
policy is actually used on this phone's `/data`.

There is a concrete prerequisite mismatch in the reference patch history.
The large reference integration commit
[`bf54c9e71d7f9a77d3c0d81a53dc0b760d68d3bc`](https://github.com/LineageOS/android_kernel_xiaomi_surya/commit/bf54c9e71d7f9a77d3c0d81a53dc0b760d68d3bc)
modifies `fs/crypto/keyring.c`, `keysetup.c` and `keysetup_v1.c`, which are not
present in the Q candidate tree; its history already included fscrypt v2 policy
support such as
[`92d36e381429b16696adf7ef1ef5fa4abadd010b`](https://github.com/LineageOS/android_kernel_xiaomi_surya/commit/92d36e381429b16696adf7ef1ef5fa4abadd010b).
Its immediate parent
[`1924eafba64de230be7237f21f6101e7f259b376`](https://github.com/LineageOS/android_kernel_xiaomi_surya/commit/1924eafba64de230be7237f21f6101e7f259b376)
removed the legacy per-file-key hardware framework (GitHub records +108/-6142
lines). The candidate, conversely, still has `fs/crypto/fscrypt_ice.c` and an
existing `dm-default-key.c`. These histories explain why the integration patch
cannot simply be applied to this tree; they do not prove the reference's
implementation matches MIUI stock or that removing PFK is safe. A viable port
would need a coherent, reviewed replacement across key lifecycle, fscrypt
policies, F2FS, dm, block crypto and UFS/ICE, with existing-data and wrapped-key
validation—not just selected files or altered CRCs.

Reproduce the focused inventory (requires the previously extracted trusted
stock archive):

```sh
python3 tools/surya-audit/test_audit_fscrypt_interfaces.py -v
python3 tools/surya-audit/audit-fscrypt-interfaces.py /tmp/surya-headers-audit.tar.xz
```

The inventory returns exit 1 for `BLOCKED` and also for `INCONCLUSIVE`, because
matching markers alone cannot certify safety. Workflow
`audit-fscrypt-interfaces.yml` runs this check read-only. The installer remains
blocked; do not boot the candidate against existing data.

Inventory workflow [50097768297](https://github.com/cnykhubs/Xiaomi_Kernel_OpenSource/actions/runs/50097768297)
completed its tests and produced the expected `BLOCKED` report. The successful
workflow result means the inventory ran, not that the blocker was resolved.

### Binderfs: IDA allocation boundary and failure cleanup fixes

Audit of the experimental binderfs port found two local correctness bugs (the
ported Lineage 19.1 version has the same code; this does not imply anything
about stock Xiaomi binderfs):

1. `ida_simple_get()`'s upper bound is **exclusive** in this source tree, but
   both control and ordinary device allocations used `BINDERFS_MAX_MINOR + 1`.
   That permits the ID `1 << MINORBITS`, outside the registered character
   device range, when the allocator is exhausted. The capped non-initial IPC
   namespace similarly used one of the four intended reserved IDs. Both
   exclusive end arguments now omit `+ 1`.
2. If `d_alloc_name()` fails after a binder-control minor is reserved, the
   inode has not yet taken ownership via `i_private`, so `iput()` cannot free
   that ID. The failure path now removes it under `binderfs_minors_mutex`
   before freeing the device and inode.

Four host-side regression checks inspect the two allocation sites, the IDA and
registered-range contracts, the four-ID reserve boundary, and the cleanup path.
They pass on the fix; inspection of the parent version found zero of the two
allocation end expressions correct. These are **static checks**, not runtime,
namespace-concurrency, fault-injection or security validation. A full build is
required separately. Binderfs remains experimental, and none of these fixes
resolves the FBE/ABI blockers or authorizes booting or flashing.

### Binderfs: rejected remount must not mutate options

A further code audit found `binderfs_remount()` passed the live `mount_opts`
directly to a parser that resets and modifies fields before it may return an
error. Thus an invalid remount, or a forbidden stats-mode change, could return
an error while still changing the live `max` option. The fix parses into a
local structure, validates stats mode, then publishes the options under the
same mutex used by device allocation. `show_options` takes a locked snapshot.
This preserves the existing parser defaults and stats-mode restriction; it does
not implement new mount semantics.

A host harness compiles the **actual remount function** with stubbed kernel
helpers and a deterministic parser, and checks that parse failure and rejected
stats change preserve the old options, a successful remount commits new
options, and the mutex is balanced. The pre-fix function compiled but failed
the rejected-remount assertion; the fixed function passes. The harness does not
exercise the actual parser, kernel VFS, locking races or a mounted binderfs.
Full kernel build and runtime validation remain required. FBE/ABI blockers and
the no-boot/no-flash decision remain unchanged.

An additional host harness now compiles the actual binder-control creation
function with stubbed kernel helpers, forces `d_alloc_name()` to fail, and checks
that the minor is released and the lock is balanced; it also checks successful
creation retains the ID and uses the corrected exclusive bound. The pre-fix
function compiles but fails the leaked-ID assertion; the fixed function passes.
This is controlled host fault simulation, **not** kernel fault injection,
namespace stress testing, or proof that binderfs is runtime-safe.

Build [50100455307](https://github.com/cnykhubs/Xiaomi_Kernel_OpenSource/actions/runs/50100455307)
successfully built the candidate containing all three binderfs fixes and ran
the host regression checks, including the fault-simulation harness. Its stock
audio module report remains 27/41 matching, 14 different, none missing, and
its release is `4.14.117-perf-g9d1ca1395`. Module-layout diagnostic
[50103465782](https://github.com/cnykhubs/Xiaomi_Kernel_OpenSource/actions/runs/50103465782)
matched its reconstruction to that build's report. FBE audit
[50103465635](https://github.com/cnykhubs/Xiaomi_Kernel_OpenSource/actions/runs/50103465635)
used that same build config and returned `RESULT: BLOCKED`: the two stock
inline-crypto options are missing, and wrapped-key and existing-data behavior
remain unvalidated. CI success is not on-device validation; installer remains
non-flashable and no candidate is approved for booting.

### Binder transaction log: device-name lifetime

The experimental binder port's transaction log kept `proc->context->name` as a
borrowed pointer. For binderfs devices that name is dynamically allocated and
freed when the device/proc references are released, whereas entries in the
fixed-size transaction logs can remain readable afterward. This creates a
potential use-after-free when the log is printed. The fix stores a bounded copy
inside each log entry and bounds the `%s` read even if a lockless log slot is
being rewritten. Failed-transaction entry copies include the owned array. This
changes only kernel-internal diagnostic storage, not the binder UAPI; it uses
additional memory for both 32-entry logs, and very long legacy names can be
truncated. It is not a proof that the existing lockless logging scheme has no
other data races.

`test_binder_log_lifetime.py` compiles the actual entry declaration and name
write with host stubs and AddressSanitizer; it frees the original name, checks
that normal and copied entries retain it, and checks the output remains bounded
for an unterminated slot. This tests the lifetime fix in isolation, not the
running kernel, concurrent transaction-log writers/readers, or device use.
The full kernel build is tracked separately; FBE/ABI remain blocked and the
installer remains deliberately non-flashable.

### Binderfs: stock-compatible ioctl field overflow guard

Both the stock embedded UAPI header and the candidate declare
`binderfs_device.major` and `.minor` as `__u8`. The current allocator, however,
can produce minors greater than 255, and the extended dynamic major range can
also exceed 255. Previously, a successful `BINDER_CTL_ADD` ioctl could silently
truncate either returned value. The candidate now rejects such a userspace
request with `-EOVERFLOW` before copying the result or installing the device;
the existing error path releases the ID and device resources. In-kernel default
device creation (`userp == NULL`) is not subject to this return-value guard.

This **does not change the stock UAPI structure or ioctl number**, but it does
intentionally change behavior for unrepresentable values from truncated success
to failure. It does not prove that the ROM never requests such values or that
binderfs operates correctly on-device. Host tests compile the actual guard with
stubs for 255/256 boundaries and check source ordering and cleanup; kernel
ioctl, allocation pressure, and runtime behavior still need testing. The
independent FBE and module-ABI blockers remain.

The full candidate build [50110318951](https://github.com/cnykhubs/Xiaomi_Kernel_OpenSource/actions/runs/50110318951)
completed successfully after the log-lifetime and UAPI overflow fixes, including
the host/AddressSanitizer regression tests. The audio module report is still
27/41 matching, 14 different, none missing; the candidate release is
`4.14.117-perf-g990b847c4`. Diagnostic
[50112940579](https://github.com/cnykhubs/Xiaomi_Kernel_OpenSource/actions/runs/50112940579)
matched the reconstructed module-layout CRCs against that build's report.
FBE audit [50112940522](https://github.com/cnykhubs/Xiaomi_Kernel_OpenSource/actions/runs/50112940522)
used the same build config and returned `RESULT: BLOCKED` for missing inline
crypto and unvalidated wrapped keys/existing data. No runtime validation or
safe-to-boot image resulted; the installer is still disabled.
