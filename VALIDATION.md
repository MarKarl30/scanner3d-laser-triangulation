# Verifikasi rilis v0.2.0 · 29 Oktober 2026

## Hasil yang dijalankan

- Python 3.12.14, dependensi langsung tercatat di requirements-tested.txt.
- `python -m pytest -q`: **64 passed, 2 skipped** (6,62 detik pada lingkungan
  pengujian ini). Dua skip adalah mesh Poisson dan ball pivoting, karena
  Open3D tidak terpasang. Waktu ini bukan benchmark laptop pengguna.
- Empat halaman Streamlit dirender dengan AppTest, termasuk kontrol laser,
  ROI mouse, penyimpanan koordinat asli, preview GGM, pilihan kalibrasi manual
  dan peringatan statusnya. Tidak membuka perangkat fisik.
- Akuisisi memakai perangkat tiruan: urutan MOVE/DONE, ON/OFF, tidak ada
  pasangan duplikat pada 360°, serta kondisi pembatalan.
- Pembaca kamera ditest dengan frame pendek, flag error, bytesused melampaui
  panjang buffer, frame valid setelah error, reset hitungan error beruntun,
  batas error, strict mode 0 dan invalid config. Frame rusak tidak dipublikasi;
  frame sebelumnya tidak dipakai sebagai pengganti.
- Laser manual ditest dengan controller tiruan: OFF saat lease berakhir,
  laser yang padam tidak dinyalakan ulang otomatis, tidak ada gerak motor,
  eksklusivitas pekerjaan dan heartbeat hanya oleh pemilik sesi.
- Firmware source dikompilasi dengan harness C++ host, memeriksa pulse
  accounting, protokol, STOP, laser D12 ON/OFF dan watchdog. Ini bukan compile
  AVR di Arduino IDE atau pengujian listrik motor/MOSFET.
- Pengujian sintetis GGM/IGGM/ABGGM, kalibrasi kamera/laser, triangulasi,
  transformasi sumbu, ekspor, checksum dan pipeline tetap dijalankan.
- Installer diuji dengan folder sementara: config, dataset, venv dan kalibrasi
  kustom dipertahankan; file yang diganti dibackup; paket rusak ditolak sebelum
  file target ditulis.
- `node tests/test_roi_canvas.cjs`: PASS, drag berskala/terbalik, perubahan
  ukuran tampilan, clamp batas, busy guard, token gambar dan kotak nol.
- `laser-scanner --version`: Scanner3D 0.2.0.
- Build wheel non-editable berhasil, import dari lokasi instalasi terpisah
  berhasil, aset ROI index.html dan roi.js tersedia pada wheel.
- Server Streamlit lokal berhasil startup; health dan halaman HTTP merespons
  200. Server dihentikan setelah tes. Interaksi browser fisik tidak diuji
  melalui tes startup ini; interaksi aplikasi diperiksa lewat AppTest/JS.
- methods.py, calibration.py dan reconstruction.py identik byte dengan
  baseline: konsolidasi ini tidak mengubah rumus ketiga metode/geometri.
- Tiga berkas kalibrasi bundled sama persis dengan sumber eksperimen yang
  sebelumnya dibagikan; tidak ada fitting ulang saat membuat rilis.
- Tool check_contrast.py disalin dari versi diagnostik yang sudah diuji
  sebelumnya; capture hardware belum dijalankan di lingkungan ini.

## Batas verifikasi

Tidak ada kamera/Arduino/motor/laser fisik yang terhubung pada lingkungan ini.
Pengujian di sini tidak membuktikan USB sudah stabil, posisi motor terukur,
ketepatan ON/OFF exposure atau akurasi dimensi scanner.
Pemulihan frame rusak perlu diuji ulang pada alat dan tidak memperbaiki sumber
gangguan koneksi. Kalibrasi manual merupakan fitting satu objek acuan dan
belum menjadi kalibrasi final atau validasi objek independen.
Open3D mesh dan Colab notebook tidak dieksekusi ulang pada rilis ini.

Dokumen verification/VALIDATION_v0.1.0.md dan benchmark_1600x900 adalah arsip
pengujian historis yang dipertahankan, bukan klaim hasil rilis/hardware baru.
