# Panduan singkat · Scanner3D v0.2.0

## A. Memperbarui aplikasi lama (praktis untuk laptop yang sudah bekerja)

1. Hentikan Streamlit dengan Ctrl+C dan tutup guvcview/Serial Monitor.
2. Ekstrak ZIP ini ke folder baru, misalnya Downloads/Scanner3D_v0.2.0.
3. Dari folder aplikasi LAMA, dengan venv aktif, jalankan:

```bash
source .venv/bin/activate
python /home/melvyn/Downloads/Scanner3D_v0.2.0/scanner3d/scripts/update_existing.py .
python -m pip install -e .
bash scripts/start_ui.sh
```

Sesuaikan path hasil ekstraksi. Installer memeriksa checksum paket sebelum
menulis, mencadangkan file yang diganti di `backups/update_v0.2.0_...`, dan
mempertahankan `config.json`, `data/`, `.venv/`, serta file tambahan Anda.
Berkas aplikasi/firmware bawaan dan kalibrasi bundled diperbarui; salinan lama
file tersebut masuk backup. Tidak ada upload firmware, gerakan motor atau
penyalaan laser saat instalasi. Pengaturan ROI/threshold lama tetap tersimpan.
Jika file sumber paket telah diubah, ekstrak ZIP yang bersih dahulu.

Di UI judul harus menampilkan v0.2.0. Pemeriksaan terminal:

```bash
laser-scanner --version
python -c 'from laser_scanner import __version__; print(__version__)'
```

Mengembalikan versi sebelumnya: hentikan aplikasi, salin kembali file yang
tercantum pada `restore_manifest.json` backup ke path aslinya; hapus hanya
file dalam daftar `added` jika diperlukan, lalu `python -m pip install -e .`.
Manifest rilis yang tersalin adalah identitas file distribusi; config/data
lokal memang dapat berbeda karena dipertahankan oleh installer.

## B. Instalasi baru

Masuk folder `scanner3d` dari hasil ekstraksi. Pakai Python 3.11/3.12;
Python 3.12 dipakai untuk verifikasi rilis ini.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
bash scripts/start_ui.sh
```

Buka http://127.0.0.1:8501. `config.json` sudah tersedia; jangan menimpa
konfigurasi yang sudah Anda sesuaikan. Alternatif dengan uv ada di README.
Dependensi memerlukan internet ketika pertama dipasang. Venv tidak dibundel
karena tidak portabel antar komputer.

Opsional untuk mesh, notebook dan pengujian:

```bash
python -m pip install -e '.[mesh]'
python -m pip install -e '.[notebook,test]'
python -m pytest -q
```

## C. Urutan pengujian

1. Sidebar: cek kamera `/dev/video4`, serial `/dev/ttyUSB0` dan konfigurasi
   1600×1200 YUYV @ 10 fps. Kunci exposure/gain/WB/fokus/zoom lalu konfirmasi.
2. Perangkat & Kalibrasi: baca status Arduino dan uji motor +8 pulsa.
3. Laser ON · atur posisi → preview → Laser OFF. Mode manual memiliki
   heartbeat dan memblokir scan/kalibrasi/motor selama aktif.
4. Scan: simpan ke sesi baru. 200 posisi = 400 gambar; foto terakhir 358,2°.
   Tidak ada langkah kembali otomatis ke 360°. Sediakan >2 GB ruang kosong.
5. ROI: tarik kotak pada foto asli dan simpan. Periksa objek di beberapa sudut.
   Hindari garis laser pada latar dan pantulan platter yang bisa menjadi halo.
6. Proses & Hasil: isi **dataset baru**, pilih kalibrasi, pilih tiga metode,
   dan folder hasil baru. Kalibrasi manual v3 tersedia pada daftar pilihan.
7. Isi Folder hasil metode sesuai output yang baru, misalnya
   `data/result_.../GGM`, lalu tampilkan point cloud atau buat mesh opsional.
8. Bandingkan dimensi dengan objek terukur. Jangan menyesuaikan ulang kalibrasi
   manual menggunakan objek uji jika ingin mengukur generalisasinya.

## D. Kamera mengirim frame rusak

Rilis ini membuang frame rusak sesaat tanpa memakai ulang gambar lama.
Default toleransi 5 frame buruk berturut-turut; yang ke-6 menggagalkan capture.
Konfigurasi `camera.max_consecutive_bad_frames: 0` mengaktifkan perilaku ketat.
Frame valid saja yang dihitung untuk guard/discard; timeout tetap berlaku.
Lihat `camera_actual.bad_frames_dropped` di manifest dan pesan terminal.
Jika error terus muncul, cek koneksi/kabel/port USB serta log kernel.
Jangan mengubah resolusi/fokus untuk menutup error karena kalibrasi akan berubah.

Tes streaming tanpa motor, setelah menutup aplikasi kamera:

```bash
v4l2-ctl -d /dev/video4 --set-fmt-video=width=1600,height=1200,pixelformat=YUYV --set-parm=10 --stream-mmap=4 --stream-count=300 --stream-to=/dev/null --verbose
journalctl -k -b --since '10 minutes ago' --no-pager | rg -i 'usb|uvc|video|reset|disconnect|error'
```

## E. Uji kontras satu pasangan (opsional)

Dari folder scanner3d dengan venv aktif, tutup Streamlit yang memakai perangkat:

```bash
python tools/check_contrast.py --capture
```

Tidak menggerakkan motor. Mengambil satu pasangan ON/OFF, memadamkan laser,
dan menyimpan preview/statistik di folder data/contrast_test_... baru.
Untuk dataset lama tanpa perangkat:

```bash
python tools/check_contrast.py --dataset data/scan_... --view 0
```

## F. Pengumpulan

ZIP ini berisi source, firmware, konfigurasi awal, kalibrasi eksperimen,
panduan metode, pengujian dan identitas rilis. Dataset fisik, hasil scan,
venv dan backup laptop tidak disertakan. Kumpulkan dataset/hasil evaluasi
terpisah bila diminta dosen; ZIP source saja bukan bukti akurasi alat.
