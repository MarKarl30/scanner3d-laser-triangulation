# Changelog

## v0.2.0 · 29 Oktober 2026

Rilis gabungan aplikasi lengkap; versi paket Python 0.2.0, tag rilis v0.2.0.

### Ditambahkan sejak baseline v0.1.0

- Laser manual ON/OFF, heartbeat serial, lease sesi browser, preview kamera,
  dan penguncian pekerjaan lain selama mode pengaturan aktif.
- ROI mouse lokal tanpa CDN; sumber dataset ON/OFF, foto kamera atau upload
  foto asli; preset dan penyimpanan koordinat piksel asli.
- Preview GGM pada ROI yang dipilih dan threshold kalibrasi laser terpisah
  dari ROI/threshold objek pada UI.
- Pilihan kalibrasi bundled asli/manual/POC dengan label eksperimen.
- Tool satu pasangan ON/OFF untuk pemeriksaan kontras tanpa gerak motor.
- Panduan pembaruan, backup/rollback file, VERSION, --version, metadata
  versi pada run/manifest, changelog, checksum dan manifest rilis.

### Diperbaiki pada konsolidasi ini

- Frame kamera pendek/bertanda error dibuang secara terbatas: maksimal 5
  berturut-turut secara default, lalu fail dengan diagnosis rinci. Bukan
  pengganti perbaikan koneksi USB. Frame rusak tidak dipakai sebagai data.
- Aset HTML/JS editor ROI ikut distribusi wheel Python.
- Konfigurasi baru mengikuti perangkat /dev/video4, 1600×1200 YUYV @ 10 fps,
  threshold awal objek 30 dan firmware source MOSFET D12.
- Pengujian ROI menggunakan fixture mandiri sehingga tidak bergantung pada
  dataset pribadi; fixture kecil memiliki ROI sesuai dimensinya sendiri.

### Tetap tersedia

Kalibrasi Zhang/bidang laser/sumbu, scan 200 posisi, GGM/IGGM/ABGGM,
PLY/NPY, mesh opsional, CLI, notebook lokal dan perbandingan hasil.
Rumus pada methods.py, calibration.py dan reconstruction.py tidak diubah
oleh konsolidasi versi ini. Adaptasi ABGGM tetap dijelaskan di METHODS.md.

### Batas rilis

Kalibrasi manual belum lolos uji objek independen. Perbaikan pembaca kamera
baru diuji secara simulasi di lingkungan ini. Pengujian perangkat fisik dan
akurasi dimensi tetap perlu dilakukan pada alat yang sebenarnya.

## v0.1.0

Baseline awal source aplikasi, metode, kalibrasi, pengolahan dan firmware.
Patch laser manual, ROI dan tool kontras sebelumnya dibagikan terpisah;
v0.2.0 menggabungkannya ke satu aplikasi.

## Tag Git (bila proyek disimpan di Git)

`v0.2.0` adalah identitas rilis pada ZIP, VERSION, UI dan metadata paket.
Tidak ada tag/remote Git yang dibuat atau dipublikasikan otomatis. Setelah
source diverifikasi dan dikomit ke repo Anda, tag dapat dibuat di repo itu:

```bash
git tag -a v0.2.0 -m 'Scanner3D v0.2.0: integrated manual laser and ROI'
```
