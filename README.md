# Scanner3D

Scanner3D adalah program skripsi untuk pemindai 3D berbiaya rendah berbasis triangulasi laser dan meja putar. Sistem menggunakan kamera USB dan laser garis untuk merekam profil objek dari berbagai sudut, lalu menggabungkannya menjadi point cloud.

**Versi:** v0.2.0  
**Penulis:** Melvyn Benaya Wijaya  
**Program Studi:** Teknik Informatika, Universitas Tarumanagara

## Fitur

- Kontrol kamera, laser, dan meja putar melalui antarmuka Streamlit.
- Kalibrasi kamera, bidang laser, dan sumbu rotasi.
- Akuisisi 200 pasangan citra laser aktif dan nonaktif pada interval 1,8°.
- Ekstraksi centerline subpiksel dengan GGM, IGGM, dan ABGGM.
- Rekonstruksi dan ekspor point cloud dalam format PLY dan NPY, dengan opsi pembuatan mesh dalam format PLY, STL, atau OBJ.

## Kebutuhan

- Linux dengan dukungan kamera V4L2. Pengembangan dilakukan di Arch Linux.
- Python 3.12 dan Arduino IDE.
- Untuk pemindaian fisik, gunakan kamera USB, laser garis, serta meja putar yang dikendalikan Arduino Uno, CNC Shield, dan driver TMC2209.

## Instalasi dan cara menjalankan

Jalankan perintah berikut dari root repository:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
bash scripts/start_ui.sh
```

Buka `http://127.0.0.1:8501`. Untuk mengaktifkan pembuatan mesh, jalankan `python -m pip install -e '.[mesh]'` di lingkungan virtual yang sama.

## Cara penggunaan

1. Untuk pemindaian fisik, unggah [firmware Scanner3D](firmware/scanner_controller/scanner_controller.ino) ke Arduino Uno melalui Arduino IDE.
2. Di UI, pilih perangkat kamera dan port serial yang sesuai, lalu cek koneksi dan pratinjau kamera.
3. Lakukan kalibrasi kamera, bidang laser, dan sumbu rotasi. Gunakan berkas kalibrasi yang sesuai dengan konfigurasi fisik alat.
4. Ambil dataset melalui menu **Scan**. Untuk mengolah hasil pemindaian sebelumnya, pilih folder dataset yang sudah tersedia.
5. Di **Proses & Hasil**, atur ROI, pilih berkas kalibrasi dan metode ekstraksi, lalu jalankan rekonstruksi dan ekspor hasil.

## Struktur repository

| Lokasi | Isi |
|---|---|
| `app.py` | Antarmuka Streamlit |
| `laser_scanner/` | Kode akuisisi, kalibrasi, ekstraksi centerline, dan rekonstruksi |
| `firmware/` | Firmware pengendali motor dan laser |
| `calibrations/` | Contoh berkas kalibrasi untuk pengujian |
| `config.example.json` | Contoh konfigurasi kamera, port serial, dan parameter pemindaian |

## Ringkasan hasil pengujian

Pada objek Origami Rubber Duck dengan konfigurasi kamera yang dinaikkan dan latar hitam matte, ABGGM menghasilkan rata-rata deviasi cloud-to-mesh terendah sebesar **0,544 mm**, sedangkan GGM menghasilkan RMSE terendah sebesar **0,929 mm**. Angka ini berasal dari satu pemindaian objek pada konfigurasi tersebut.

## Dokumentasi

- [Panduan instalasi dan penggunaan](QUICK_START.md)
- [Penjelasan metode GGM, IGGM, dan ABGGM](METHODS.md)
- [Panduan berkas kalibrasi](calibrations/README.md)
- [Hasil verifikasi dan batas pengujian](VALIDATION.md)
