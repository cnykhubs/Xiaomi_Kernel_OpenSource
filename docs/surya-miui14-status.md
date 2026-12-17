# Status awal port surya ke MIUI 14

Ini bukan kernel yang terverifikasi atau siap di-flash. Jangan flash artefak
workflow. Perubahan dilakukan di branch sesi, tanpa mengubah branch asal.

## Yang diketahui dari checkout

* Makefile menyatakan Linux 4.14.117; ini versi source, **bukan** versi boot
  stok MIUI 14.
* Tidak ada defconfig bernama surya di `arch/arm64/configs`. Ada
  `vendor/atoll_defconfig` dan `vendor/atoll-perf_defconfig`, tetapi belum
  terbukti mana yang tepat untuk perangkat/build stok. Keduanya mengaktifkan
  IKCONFIG, modul, dan Android binder IPC; ini adalah fakta konfigurasi repo,
  bukan hasil perbandingan dengan stok.
* Belum ada perubahan defconfig, DTS, atau driver. DTB/DTBO stok belum tersedia
  dan layout boot belum diverifikasi. Tidak ada klaim bahwa kernel ini dapat
  menggunakan modul vendor stok atau menjalankan Android 12.

## Data stok yang diperlukan

Akses ke dump GitLab yang diberikan gagal dari lingkungan ini. Sediakan
`boot.img` dari V14.0.1.0.SJGMIXM, serta `dtbo.img` dan, jika terpisah,
`dtb.img`/partisi vendor boot yang relevan. Jangan memasukkan image proprietary
ke Git. Sertakan sumber dan checksum SHA-256 untuk memastikan versinya. Jangan
anggap `boot.img` menyertakan DTB tanpa memeriksa layout yang sebenarnya.

Pada mesin yang memiliki berkas tersebut, percobaan awal:

```sh
sha256sum boot.img
scripts/extract-ikconfig boot.img > stock.config
```

Jika ekstraksi gagal, itu **tidak membuktikan** IKCONFIG nonaktif: image mungkin
perlu di-unpack/dekompresi, format kompresinya tidak didukung, atau image rusak.
Gunakan alat unpack boot yang tepercaya untuk memeriksa header dan mendapatkan
kernel, lalu ulangi `scripts/extract-ikconfig` pada kernel yang di-unpack.
Ekstrak/dekompresi kernel sesuai formatnya dan cari `Linux version` dalam image
hasil dekompresi (misalnya `strings <kernel-yang-sudah-didekompresi> | grep -F
'Linux version '`). Catat seluruh baris dan asal image; jangan menyimpulkan
versi dari source repo. Jika tidak ditemukan, laporkan sebagai tidak diketahui.

Setelah defconfig perangkat yang benar teridentifikasi, jalankan `make
ARCH=arm64 O=<output> <defconfig>` dengan toolchain yang sesuai untuk
menghasilkan `.config` lengkap, kemudian bandingkan menggunakan
`python3 scripts/diffconfig stock.config <output>/.config`. Defconfig mentah
hanya berisi sebagian opsi: perbandingan langsung dengannya dapat menyesatkan.
Evaluasi opsi yang tidak tersedia pada source Android 10 secara terpisah; jangan
langsung menyalin simbol yang tidak dikenal.

## Workflow eksperimental

Jalankan `Experimental kernel build (not flashable)` secara manual dan masukkan
path defconfig yang ada relatif ke `arch/arm64/configs`. Workflow mencoba
clang-14 dan GNU cross-binutils di Ubuntu 22.04; toolchain ini belum terbukti
cocok. Build belum dijalankan atau diuji. Log Actions memuat error asli bila
build gagal. Workflow hanya menargetkan `Image.gz`, tidak membangun DTB/DTBO,
dan jika berhasil mengemas template AnyKernel3 yang sengaja langsung keluar
dengan error, tanpa melakukan flash. Itu **bukan installer yang siap dipakai**.

Sebelum membuat installer fungsional perlu memverifikasi format kernel, letak
DTB (termasuk kemungkinan DTB terlampir pada kernel), partisi/slot boot,
AVB, modul, dan mempertahankan DTB/DTBO stok. Tidak menyertakan file DTB pada
ZIP saja tidak menjamin DTB stok terjaga jika DTB berada di dalam kernel lama.
Penggantian installer yang dinonaktifkan memerlukan keputusan dan pengujian
lanjutan; tidak dilakukan dalam perubahan ini.

## Risiko

* Kamera: driver, ABI dan modul vendor dapat tidak cocok.
* Fingerprint dan sensor: driver, firmware, modul, HAL atau konfigurasi DT
  dapat tidak cocok.
* Charging: driver, kontrol daya/thermal dan konfigurasi DT dapat tidak cocok;
  kegagalan bisa berdampak pada keselamatan perangkat.
* Boot/keamanan: format boot, DTB/DTBO, AVB, enkripsi dan modul vendor tidak
  terverifikasi; bootloop atau kehilangan data mungkin terjadi.

## Mirror image stok lewat Actions

Workflow `Mirror selected stock boot images` mencoba mengakses dump GitLab
publik pada ref yang diberikan, meresolusi ref ke commit, dan mencari hanya
`boot.img`, `dtbo.img`, `dtb.img`, serta `vendor_boot.img`. `boot.img` wajib;
yang lain opsional. Jika nama yang sama ditemukan lebih dari sekali, akses
GitLab gagal, atau boot.img tidak ada, workflow berhenti tanpa commit. Unduhan
dibatasi 90 MiB per file karena batas objek GitHub; Git LFS pointer tidak
diterima sebagai image. Hasilnya dikomit ke `stock-dump/V14.0.1.0.SJGMIXM/`
dengan manifest asal, ukuran, SHA-256 dan commit dump. File biner stok dapat
memiliki batasan redistribusi/lisensi; image tersebut tidak otomatis diverifikasi
asli atau cocok hanya karena berhasil diunduh. Mengubah branch ini tidak
mengubah branch sumber `surya-q-oss`.

Workflow berjalan saat file workflow atau skrip mirrornya dipush ke branch
sesi, dan dapat dipicu manual jika GitHub mengizinkan workflow dispatch. Ia
memerlukan Actions diaktifkan dan izin `contents: write` untuk push; runner
GitHub harus dapat menjangkau GitLab publik. Jika GitHub menolak akses/push,
periksa log Actions dan pengaturan izin repository.

Run Actions 50044221558 gagal dengan `HTTP Error 429: Too Many Requests`
dari GitLab. Skrip memakai retry terbatas dan `Retry-After` bila tersedia;
rate limit dari GitLab tetap dapat menghalangi mirror.
