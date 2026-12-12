# Laser Scanner — GGM, IGGM, ABGGM

Versi **0.2.0** · tag rilis **v0.2.0** · 29 Oktober 2026. Python dan Streamlit berjalan
lokal di Arch Linux; Colab menggunakan local runtime. Konfigurasi awal adalah
1600×1200 YUYV dengan target 10 fps, Arduino Uno + CNC Shield + TMC2209, 1/8 microstep,
200 posisi (0°–358,2°), 8 pulsa per posisi dan dua citra ON/OFF per posisi.
Satu sesi lengkap menghasilkan 400 frame, bukan 200 file gambar.

**Mulai dari uji perangkat, bukan langsung scan 200 posisi.** Kode pengolahan
dan firmware disertakan, tetapi integrasi fisik tidak dapat divalidasi tanpa alat.
Lihat `VALIDATION.md` untuk hasil pemeriksaan yang benar-benar dilakukan dan
`METHODS.md` untuk pilihan matematis, batas reproduksi paper, serta evaluasi.


## Mulai dari sini

Ini **aplikasi lengkap**, bukan patch tambahan. Laser manual dan editor ROI
sudah terintegrasi; jangan pasang installer patch lama di atas versi ini.

- [QUICK_START.md](QUICK_START.md): instalasi baru atau pembaruan aplikasi lama.
- [CHANGELOG.md](CHANGELOG.md): perubahan versi dan tag rilis.
- [calibrations/README.md](calibrations/README.md): pilih kalibrasi asli/manual.
- [VALIDATION.md](VALIDATION.md): pengujian rilis dan batas verifikasi.
- [METHODS.md](METHODS.md): persamaan dan adaptasi metode yang perlu dilaporkan.

Fitur: status Arduino dan uji motor; laser manual ON/OFF dengan preview;
kalibrasi kamera/laser/sumbu dan penggabungan; scan 200 posisi ON/OFF;
ROI mouse dari dataset, kamera atau foto asli; preview pusat laser;
GGM/IGGM/ABGGM; ekspor PLY/NPY; mesh PLY/STL/OBJ opsional;
perbandingan hasil, CLI, Colab local runtime dan uji kontras.

Pengaturan awal: `/dev/video4`, **1600×1200 YUYV @ 10 fps**, serial
`/dev/ttyUSB0`, microstep fisik 1/8. Nomor perangkat perlu diperiksa pada laptop.
Konfirmasi kontrol kamera awalnya OFF; cek dan kunci pengaturan sebelum capture.
ROI contoh `[350,360,910,585]` harus diatur ulang untuk objek yang sedang diuji.
Kalibrasi tidak otomatis dipilih: pengolahan 3D memerlukan berkas yang sesuai.

## 1. Instalasi pada laptop Arch Linux

Gunakan Python 3.11 atau 3.12 untuk kompatibilitas paket, khususnya Open3D
opsional. Python 3.13 belum dijadikan lingkungan uji paket ini. Jangan memasang
dependensi proyek ke Python sistem Arch. Jika Python sistem sudah lebih baru,
gunakan interpreter terpisah, misalnya melalui `uv`.

```bash
sudo pacman -S --needed base-devel v4l-utils
# Jika belum punya uv, pasang melalui paket Arch yang tersedia pada sistemmu.
# uv akan mengunduh interpreter, bukan mengganti Python sistem.
uv python install 3.12
cd /lokasi/hasil-ekstraksi/scanner3d
uv venv --python 3.12 .venv
source .venv/bin/activate
uv pip install -e '.[notebook,test]'
cp config.example.json config.json
python -m pytest -q
```

Jika `python3.12` sudah ada, alternatif tanpa uv:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[notebook,test]'
```

Mesh bersifat langkah opsional setelah point cloud:

```bash
uv pip install -e '.[mesh]'
```

Internet diperlukan saat instalasi. Setelah paket tersedia, pengoperasian melalui
Streamlit tidak membutuhkan internet. Colab sebagai situs tetap membutuhkan
akses internet; komputasinya menggunakan laptop.

## 2. Perangkat dan firmware

Firmware: `firmware/scanner_controller/scanner_controller.ino`. Buka folder
sketch tersebut pada Arduino IDE, pilih board Arduino Uno dan port yang tepat,
lalu upload. Tutup Serial Monitor sebelum Python membuka port.

Pin mengikuti rincian kode uji sebelumnya: STEP D2, DIR D5, ENABLE D8 aktif LOW.
Pulsa HIGH/LOW masing-masing 2500 µs; tidak ada gerakan otomatis saat boot.
Firmware tidak mengatur Vref atau microstep melalui UART. Pasang TMC2209 pada
mode 1/8 sesuai pinout modul sebenarnya; susunan jumper A4988 tidak boleh
langsung diasumsikan berlaku. Nilai Vref 1,2 V dicatat dari pengukuran pengguna,
bukan hasil verifikasi arus motor oleh program.

Rilis ini memakai `LASER_PIN = 12` sesuai wiring MOSFET SIG D12 pada alat.
Gunakan catu laser 5 V yang sesuai dan common ground. Firmware lama yang sudah
bekerja dengan protokol ini dan pin D12 dapat tetap dipakai. Pin D2/D5/D8 dan serial D0/D1 tidak boleh
dipakai bersama laser. Program menolak laser ON dan scan objek jika pin belum
ditetapkan. Jangan menghubungkan beban laser langsung ke pin Arduino.

Protokol serial 115200 baud:

| Perintah | Balasan | Arti |
|---|---|---|
| `STAT` | `STATUS {json}` | Posisi pulsa relatif, konfigurasi dan keadaan laser |
| `MOVE 8` | `ACK MOVE`, lalu `DONE <posisi>` | 8 pulsa; host menunggu DONE |
| `LASER 1` / `LASER 0` | `OK LASER 1/0` | Kendali saklar laser |
| `ZERO` | `OK ZERO` | Menetapkan hitungan sekarang sebagai nol, tanpa gerak |
| `STOP` | `STOPPED <posisi>` | Menghentikan pulsa dan memadamkan laser |

Satu MOVE dibatasi ±1600 pulsa. Motor tetap enabled untuk mempertahankan posisi.
Firmware menangani STOP tanpa loop gerakan yang memblokir, dan memadamkan laser
jika tidak menerima perintah selama 15 detik. Pembukaan serial Uno biasanya
mereset mikrokontroler/hitungan; tidak ada homing fisik atau encoder.
Python tidak otomatis mengulang MOVE yang timeout, sebab gerakan mungkin sudah
terjadi. Setelah timeout, periksa ulang posisi dan mulai sesi baru.

Periksa perangkat:

```bash
v4l2-ctl --list-devices
v4l2-ctl -d /dev/video4 --list-formats-ext
v4l2-ctl -d /dev/video4 --list-ctrls-menus
ls -l /dev/serial/by-id/
```

Gunakan path `/dev/serial/by-id/...` jika tersedia. Pastikan akun memiliki izin
membaca kamera dan port serial; periksa grup pemilik perangkat pada laptop.
Hentikan guvcview sebelum membuka kamera melalui aplikasi.

Kunci exposure, gain, white balance, fokus dan zoom melalui kontrol yang benar
untuk kamera tersebut. Nama/nilai kontrol berbeda antardriver; lihat hasil
`--list-ctrls-menus`. Program tidak menganggap kontrol terkunci hanya karena
permintaan pengaturan dikirim. Checkbox konfirmasi pada UI adalah pernyataan
operator, bukan hasil pemeriksaan otomatis seluruh kontrol kamera.

## 3. Jalankan Streamlit

```bash
./scripts/start_ui.sh
```

Buka alamat lokal yang ditampilkan, biasanya `http://127.0.0.1:8501`. UI:

1. **Perangkat & Kalibrasi**: baca Arduino, uji gerak 8 pulsa, foto checkerboard,
   kalibrasi kamera, bidang laser, sumbu, dan gabungkan parameter.
2. **Scan**: ambil 200 pasangan ON/OFF ke folder sesi baru.
3. **Proses & Hasil**: ekstraksi 2D, rekonstruksi jika kalibrasi tersedia,
   inspeksi pasangan, preview 3D, unduh PLY, dan pembuatan mesh.
4. **Perbandingan**: waktu per metode/posisi dan benchmark sintetis.

Satu pekerjaan aktif untuk satu proses aplikasi. Tombol penghentian UI
menunggu langkah/pasangan aktif selesai; bukan emergency stop perangkat keras.
Jangan menjalankan akses kamera/Arduino dari notebook dan UI secara bersamaan.
Proses akuisisi di CLI dapat dihentikan dengan Ctrl+C; penutupan sesi berusaha
memadamkan laser dan manifest ditandai gagal/parsial.

## 4. Urutan commissioning

1. Baca status Arduino. Tes gerak 8 pulsa; cocokkan perpindahan 1,8° secara fisik
   dan pastikan setting 1/8 benar, bukan hanya angka dalam kode.
2. Ambil preview kamera. Periksa ukuran/format aktual serta fokus dan exposure.
3. Setelah saklar laser siap, uji pasangan ON/OFF pada objek diam. Periksa citra
   selisih; pastikan tidak ada frame dengan keadaan laser yang tertukar.
4. Uji beberapa kombinasi jeda dan jumlah frame buang. Nilai awal 0,5 detik
   dan 5 frame adalah parameter awal, belum hasil pengukuran kameramu.
5. Kalibrasikan kamera, laser dan sumbu, inspeksi residual dan geometri.
6. Mulai scan kecil untuk uji alur (`views` harus membagi 1600); kemudian
   kembali ke 200 posisi untuk pengambilan dataset penelitian.

Pembaca V4L2 mempertahankan stream, mengambil frame pada thread tersendiri,
menyalin data sebelum buffer dikembalikan ke driver, dan hanya menyimpan frame
setelah masa tunggu serta jumlah frame baru yang diminta terlewati. Timestamp
driver dan waktu penerimaan host dicatat. Waktu penerimaan host **bukan** bukti
waktu awal exposure. Kesesuaian ON/OFF harus dibuktikan pada kamera fisik.

## 5. Kalibrasi kamera (Zhang)

Isi jumlah **sudut internal**, bukan jumlah kotak, serta panjang sisi kotak
terukur dalam mm. Nilai UI 9×6 dan 20 mm hanya contoh. Gunakan papan kaku/rata.
Ambil 15–25 pose dengan variasi kemiringan, jarak dan cakupan bidang pandang.
Papan diam saat foto; laser OFF. Foto PNG kanal Y dibuat dari frame YUYV yang
juga disimpan. Program membutuhkan minimal 10 foto dengan pola terdeteksi.

OpenCV `calibrateCamera` menghasilkan K dan koefisien distorsi, RMS reproyeksi
global dan per foto. RMS rendah belum membuktikan akurasi mm; cakupan pose dan
kerataan target tetap penting. Jangan mengubah resolusi, fokus, zoom, atau
geometri kamera setelah kalibrasi.

## 6. Kalibrasi bidang laser

Pertahankan kamera dan laser. Letakkan checkerboard pada beberapa kedalaman
dan orientasi. Pada setiap pose, simpan ON/OFF tanpa menggerakkan papan di antara
keduanya. Minimal tiga pose, disarankan 8–15 yang benar-benar bervariasi.
Pose papan dihitung dari foto OFF. Pusat laser di dalam convex hull sudut papan
ditriangulasi terhadap bidang papan, lalu seluruh titik dicocokkan menjadi
bidang laser menggunakan RANSAC + SVD. Toleransi RANSAC awal 0,3 mm dapat
diubah lewat API; itu parameter fitting, bukan klaim akurasi scanner.

Kalibrasi bersama default memakai GGM. Berkas yang sama digunakan untuk tiga
metode saat rekonstruksi; pengaruh metode terhadap kalibrasi tidak dibandingkan
dalam eksperimen utama. Simpan dan laporkan pilihan ini.

## 7. Kalibrasi sumbu dan origin

Pasang checkerboard secara kaku pada turntable, misalnya pada penyangga yang
ikut berputar. Kamera tetap. UI mengambil sembilan pose dengan 40 pulsa
(9°) per perpindahan, rentang total 72°. Posisikan papan mula-mula agar tetap
terlihat sepanjang rentang. Papan satu sisi umumnya tidak bisa terlihat selama
360°, sehingga kalibrasi sumbu **tidak** memakai scan penuh 200 posisi.

Pose papan terhadap kamera diperoleh dengan solvePnP. Optimasi mencari satu
sumbu yang menjelaskan rotasi dan translasi papan pada sudut yang diperintahkan.
Periksa RMS translasi/rotasi dan konsistensi urutan sudut checkerboard; deteksi
origin papan yang tertukar dapat merusak estimasi.

Fit ini menghasilkan **garis sumbu**, bukan tinggi permukaan platter.
Saat penggabungan, `table_z_sign` menentukan orientasi +Z dan `origin_shift_mm`
memindahkan origin sepanjang +Z dari titik hasil fit. Tentukan shift dari suatu
referensi fisik terukur. Sebelum itu, batas `z_min_mm` dan `z_max_mm` dibiarkan
`null`; jangan menyebut tinggi relatif ini sebagai ketinggian dari platter.
Radius awal 75 mm adalah batas wilayah kerja dari proposal, dapat disesuaikan.

## 8. Data dan pengolahan

Folder scan menyimpan `view_0000_on.yuyv`, `view_0000_off.yuyv`, dst. serta
`manifest.json`. Berkas adalah YUYV yang diterima kamera, **bukan RAW Bayer**.
Metadata memuat stride, format/colorimetry aktual, nomor frame, timestamp,
checksum, sudut perintah, konfigurasi dan status complete/failed/cancelled.
Pada stride rapat, 400 frame membutuhkan 1,536 GB desimal; hasil/preview
memerlukan ruang tambahan. Folder yang sudah ada tidak ditimpa saat scan.
Sesi gagal mempertahankan pasangan yang sudah dicatat. Tidak ada resume motor
otomatis setelah reset/disconnect; mulai sesi baru dengan acuan sudut baru.

Processing memeriksa checksum, membaca pasangan satu per satu, mengambil Y,
menghitung `max(float(Y_on)-float(Y_off),0)`, lalu menerapkan preprocessing
bersama dan ekstraksi. Threshold hanya menentukan support; bobot centroid
tetap intensitas, bukan mask biner. Hasil pusat disimpan dalam NPZ dengan flag
interpolasi. Distorsi dikoreksi pada koordinat pusat, bukan dengan mengubah
seluruh citra intensitas terlebih dahulu.

Jika kalibrasi tersedia: ray–plane intersection → transformasi ke koordinat
tabel → rotasi balik → point cloud mentah → pemotongan/voxel/outlier removal.
PLY dan NPY mentah/filtered disimpan terpisah. Semua satuan spasial mm; STL
tidak menyimpan metadata satuan sehingga pilih mm ketika mengimpornya.
Titik hasil interpolasi ABGGM tidak masuk rekonstruksi secara default.

Contoh CLI:

```bash
laser-scanner --config config.json snapshot data/camera_poses
laser-scanner --config config.json camera-calibrate data/camera_poses data/camera.json --cols 9 --rows 6 --square-mm 20
laser-scanner --config config.json laser-sample data/laser_poses
laser-scanner --config config.json laser-calibrate data/laser_poses data/laser.json --camera data/camera.json --cols 9 --rows 6 --square-mm 20
laser-scanner --config config.json axis-capture data/axis_poses
laser-scanner --config config.json axis-calibrate data/axis_poses data/axis.json --camera data/camera.json --cols 9 --rows 6 --square-mm 20
laser-scanner combine data/camera.json data/laser.json data/axis.json data/calibration.json
laser-scanner --config config.json capture data/scan_001
laser-scanner --config config.json process data/scan_001 data/result_001 --calibration data/calibration.json
laser-scanner --config config.json benchmark data/synthetic_001
```

Ganti dimensi checkerboard contoh dengan target aktual. Tanpa berkas kalibrasi,
`process` hanya menghasilkan pusat 2D; program tidak mengarang parameter 3D.

## 9. Colab local runtime

```bash
./scripts/start_local_runtime.sh
```

Di Colab pilih Connect → Connect to local runtime, lalu masukkan URL lokal
beserta token dari Jupyter. Gunakan `Scanner3D_Local_Runtime.ipynb`, ubah
`PROJECT` menjadi path hasil ekstraksi pada laptop. Notebook menyediakan
inspeksi, benchmark, capture opsional dengan flag eksplisit, dan pengolahan.
UI dapat dijalankan dari terminal atau diluncurkan notebook; akses melalui
`http://127.0.0.1:8501`, tanpa tunnel publik.

## 10. Evaluasi skripsi

Benchmark sintetis melaporkan galat horizontal pada pusat subpiksel dan waktu
ekstraksi, dengan seed tercatat. Itu bukan akurasi scanner fisik. Pada dataset
nyata, waktu dan jumlah titik tersedia otomatis; akurasi mm memerlukan dimensi
acuan terukur atau referensi geometri. Gunakan CloudCompare/MeshLab untuk
registrasi rigid tanpa scaling dan inspeksi deviasi terhadap STL, dengan
prosedur dan rentang warna sama untuk tiga metode. Perubahan STL ke benda
fisik juga termasuk sumber perbedaan; jangka sorong tetap diperlukan.

Jalankan benchmark semua metode pada laptop dan kondisi daya yang sama.
Waktu pada lingkungan pengujian paket bukan prediksi waktu laptop i7 pengguna.
Mesh Poisson bisa menghaluskan atau menutup daerah tanpa pengamatan; nilai
akurasi utama tetap dilaporkan dari point cloud sesuai rancangan penelitian.

## Sumber

- Li et al. (2017), *Sub-Pixel Extraction of Laser Stripe Center Using an
  Improved Gray-Gravity Method*, DOI https://doi.org/10.3390/s17040814
- Zhang et al. (2022), *Adaptive Bidirectional Gray-Scale Center of Gravity
  Extraction Algorithm of Laser Stripes*, DOI https://doi.org/10.3390/s22249567
- OpenCV calibration: https://docs.opencv.org/4.x/dc/dbb/tutorial_py_calibration.html
- V4L2: https://docs.kernel.org/userspace-api/media/v4l/v4l2.html
- Colab: https://research.google.com/colaboratory/local-runtimes.html

Implementasi ini ditulis baru dari uraian dan persamaan. Bukan kode resmi
penulis paper. Rincian adaptasi dan parameter yang tidak ditentukan paper
tercantum pada METHODS.md.
