# Catatan implementasi matematis

Dokumen ini membedakan persamaan paper dan keputusan implementasi. Paket ini
bukan kode resmi penulis dan tidak diklaim sebagai reproduksi identik seluruh
eksperimen paper. Sumber utama:

1. Li, Zhou, Huang, Liu (2017), Sensors 17:814,
   https://doi.org/10.3390/s17040814 — GGM dan IGGM, Sec. 2.1–2.2, Eq. 1–13.
2. Zhang, Li, Zhang, Ma (2022), Sensors 22:9567,
   https://doi.org/10.3390/s22249567 — ABGGM, Sec. 2.2–2.6, Eq. 1–7.

Teks lengkap diperiksa melalui layanan fullTextXML Europe PMC dengan ID
PMC5422175 dan PMC9784518. Artikel sumber berlisensi CC BY 4.0; dokumen ini
merangkum dan mengimplementasikan, tidak menyalin seluruh artikel.

## Koordinat dan preprocessing bersama

API mengeluarkan `(u,v)=(kolom,baris)` pada citra asli. Susunan scanner
menghasilkan garis dominan vertikal. Kedua paper menggambarkan center per kolom
pada garis dominan horizontal. Implementasi mentransposisi citra sementara,
menghitung pada koordinat paper, kemudian menukar koordinat kembali.
Piksel pertama berkoordinat 0, konsisten dengan OpenCV.

Masukan: `D = max(float32(Y_ON)-float32(Y_OFF), 0)`. Penggunaan kanal Y dan
ON/OFF adalah adaptasi untuk rancangan scanner ini. Ini tidak identik dengan
konversi RGB `0.3R+0.59G+0.11B` pada Eq. 1 paper ABGGM. Kanal Y berasal dari
pipeline kamera dan belum tentu respons radiometrik linear sensor. Karena itu
angka galat dari paper tidak boleh langsung dipindahkan ke alat ini.

ROI dan Gaussian sigma adalah konfigurasi bersama. Sigma default 0 berarti
tidak ada filter Gaussian tambahan. Citra intensitas dipertahankan; mask
threshold hanya memilih support. Bobot centroid bukan nilai biner 0/1.
Pada v0.2.0 threshold awal objek 30 unit Y (versi awal 12); ini nilai awal untuk dituning pada
dataset kalibrasi, kemudian dibekukan sebelum dataset uji dibandingkan.
Normalisasi oleh maksimum global tidak mengubah centroid berbobot karena
faktor skala yang sama saling menghapus; nilai threshold disimpan dalam unit
intensitas masukan agar transparan.

## GGM

Eq. 1 Li: `center=sum(position*intensity)/sum(intensity)` pada tiap penampang.
Penampang tanpa bobot positif tidak menghasilkan center. Asumsi satu stripe
utama per penampang tetap berlaku: dua pantulan terpisah dapat menghasilkan
centroid di antaranya. Sistem tidak mengklaim otomatis menyelesaikan semua
pantulan/occlusion.

## IGGM

| Tahap | Kesesuaian / pilihan |
|---|---|
| Estimasi awal | GGM, Eq. 1 |
| Geometri lokal | Moving least squares, Eq. 2–5; basis kuadratik lokal `[1,dx,dx²]` |
| Bobot MLS | `1-6r²+8r³-3r⁴` untuk `r<=1`, nol di luar support |
| Radius kurvatur | `(1+f'²)^(3/2)/abs(f'')`; lurus diperlakukan sebagai tak hingga |
| Lebar adaptif | Nominal radius dan interpolasi w_min–w_max, Eq. 6–9 |
| Pemilihan persegi panjang | Proyeksi dot-product pada tangent/normal; setara tes sisi Eq. 10 |
| Perpindahan center | Rata-rata jarak bertanda berbobot intensitas sepanjang normal, Eq. 11–13 |

Width berada sepanjang tangent; length berada sepanjang normal. Nilai awal:
support MLS 10 px, w_min 3 px, w_max 15 px, length 24 px, scale 10. Ini parameter
awal proyek, bukan klaim parameter optimal/identik eksperimen paper. Garis
terputus dipisahkan menurut kolom yang hilang sebelum fitting. Jika tetangga
kurang/rank tidak mencukupi, geometri lokal menggunakan arah penampang awal.
Satu perhitungan koreksi center dilakukan, bukan menambahkan loop iteratif yang
tidak ditentukan pada Eq. 13.

## ABGGM: implementasi operasional yang terdokumentasi

ABGGM disediakan, tetapi beberapa detail paper tidak cukup untuk menjamin
reproduksi unik. Output harus disebut implementasi berbasis Zhang et al.
dengan pilihan berikut dilaporkan, khususnya saat dimasukkan ke skripsi.

| Komponen | Implementasi | Status |
|---|---|---|
| Area awal | ROI yang sama dengan metode lain | Adaptasi perbandingan terkendali |
| Area sekunder | Sampling kolom dengan seed tetap, mencari run 4 piksel sesuai Sec. 2.4 | Paper tidak menetapkan jumlah sampel; default 64 |
| Perlindungan crop | Perluas crop agar seluruh support threshold tetap tercakup | Tambahan proyek agar sampling tidak membuang cabang garis |
| Centroid dua arah | P1/P2 berbobot intensitas, Eq. 4 | Persamaan sumber |
| Upper contour | Piksel threshold pertama pada setiap kolom internal | Pilihan diskretisasi kontur |
| Asosiasi | Pencarian arah yang sama, toleransi lintang 0,5 px, jarak <=tau/2 | Operasionalisasi Eq. 5; paper ambigu menyebut tau/full/half width |
| Direction gate | Tolak centroid jika panjang support sepanjang arah hitung >tau | Tambahan proyek; dapat dinonaktifkan lewat `abggm_direction_gate=false` |
| Gabungan | Rata-rata koordinat jika kedua kandidat ada; selain itu pertahankan satu | Eq. 6 |
| Optimasi slope | Least-squares k,b; perbandingan bertanda `k1>k`; update berurutan | Mengikuti bentuk Eq. 7, bukan mengganti dengan slope absolut |
| Bobot empat tetangga | Default `[0.125,0.375,0.375,0.125]`, jumlah 1 | Nilai pilihan implementasi; paper menyebut a1–a4 tanpa nilai numerik eksplisit |
| Tepi/gap | Tidak mengoptimasi dua titik tepi tiap segmen; tidak melintasi gap | Aturan batas proyek |
| Pelengkapan gap | Linear slope/intercept antartitik batas, maksimal jumlah yang dikonfigurasi | Paper menyebut pelengkapan tetapi tidak memberi aturan rinci |

Direction gate diperlukan agar centroid sepanjang arah panjang suatu garis
lurus tidak diperlakukan sebagai center transversal. Tanpanya, asosiasi
dua arah dapat menciptakan center palsu di pertengahan garis. Gate ini
**tambahan metode**, sehingga hasil default tidak boleh disebut implementasi
literal tanpa modifikasi. Dengan menonaktifkannya, pengguna dapat memeriksa
sensitivitas hasil, tetapi itu juga belum menjamin identik dengan kode penulis.

Pelengkapan gap default **off** (`abggm_max_gap=0`), bukan dianggap titik
pengamatan. Jika dinyalakan, titik tambahan diberi flag `interpolated=true`.
Rekonstruksi default mengecualikannya; pengguna dapat secara eksplisit mengubah
`include_interpolated` dan wajib melaporkannya. Ini juga berarti default belum
menerapkan pelengkapan breakpoint sebagai tahapan aktif seperti uraian paper.

## Kalibrasi dan rekonstruksi

Kalibrasi kamera dengan checkerboard planar menggunakan OpenCV
`calibrateCamera` (inisialisasi planar Zhang + optimasi reproyeksi).
Bidang laser: pose papan dari `solvePnP`; untuk ray r dan normal papan n pada
translasi t, `P=r*(n.t)/(n.r)`. Fit bidang `n_laser.P+d=0` dengan RANSAC/SVD.
Rekonstruksi objek: `P=r*(-d)/(n_laser.r)` dengan ray dari koordinat center
yang sudah dikoreksi distorsinya. Ray sejajar bidang dan titik di belakang
kamera ditolak. Kalibrasi bidang bersama memakai GGM secara default.

Sumbu: satu target checkerboard kaku diputar pada sudut perintah. Fit arah n
dan titik c dengan `R_j≈Q(n,theta_j)R_0`,
`t_j≈Q(n,theta_j)(t_0-c)+c`. Titik pada suatu garis sumbu mempunyai kebebasan
sepanjang sumbu; constraint memilih titik terdekat ke mean translasi target.
Residual orientasi dikalikan 20 mm/rad sebagai bobot operasional terhadap
residual translasi; laporkan dua RMS terpisah, bukan menganggap bobot ini hukum
fisik. Sudut input masih open-loop, bukan hasil encoder.

Origin dan basis tabel disimpan eksplisit. Setelah transformasi, rotasi balik
memakai sudut negatif terhadap sumbu positif yang sesuai. Tidak ada ICP antar
view pada pipeline utama yang dapat menyamarkan kesalahan sumbu/motor.

## Evaluasi dan keterbatasan

Benchmark sintetis menghasilkan garis lurus, kurva, sudut tajam dengan noise
terkontrol dan seed tetap. Profil kurva memakai pendekatan jarak normal lokal,
bukan simulasi optik sensor lengkap. Galat yang dilaporkan adalah **galat
horizontal u terhadap ground truth pada v keluaran**, bukan jarak normal
geometris; tepi 10 px dan titik interpolasi dikecualikan. Waktu menggunakan
`perf_counter`, warmup terpisah dan median pengulangan.

Evaluasi fisik belum otomatis menghasilkan RMSE dimensi atau completeness
permukaan karena memerlukan definisi fitur/acuan dan dataset nyata. Paket
tidak mengisi angka tersebut dengan asumsi. Ekspor point cloud dipakai untuk
CloudCompare/MeshLab dan pengukuran terhadap jangka sorong/STL. Gunakan
registrasi rigid tanpa scaling; laporkan kesalahan cetak versus STL.

Verifikasi algoritma pada citra sintetis bukan bukti bahwa IGGM atau ABGGM
pasti unggul pada scanner. Semua metode diproses bergantian dengan citra,
kalibrasi bersama dan postprocessing identik; parameter metode internal
dicatat. Pilihan direction gate dan interpolasi ABGGM harus masuk metodologi.


## Perubahan antarmuka v0.2.0

Editor ROI memakai koordinat piksel asli dan tidak meresize citra perhitungan.
ROI/threshold dipakai bersama ketiga metode. Kalibrasi laser pada UI memakai
threshold tersendiri (awal 50) dan tidak memakai ROI objek. CLI
`laser-calibrate` masih membaca konfigurasi extract yang diberikan; gunakan
konfigurasi kalibrasi terpisah dengan `roi: null`.

Penanganan frame rusak hanya mengubah akuisisi: frame tidak dipublikasikan,
tidak dihitung sebagai frame baru, dan tidak disimpan. Tidak ada penggantian
frame dengan gambar sebelumnya. Batas awal membuang maksimal 5 frame buruk
berturut-turut; frame buruk ke-6 menghentikan pembaca. Timeout `fresh()` tetap
berlaku. Jumlah frame yang dibuang dicatat pada `camera_actual` manifest scan.
Perubahan ini tidak membetulkan penyebab gangguan USB atau hardware.

Kalibrasi manual yang dibundel adalah kompensasi empiris terhadap satu objek
acuan. Ia tidak mengubah rumus ekstraksi atau melakukan scaling point cloud.
Gunakan sebagai eksperimen terpisah dan uji objek lain tanpa fitting ulang.
