# Kontrol laser manual · v0.2.0

Fitur sudah terintegrasi pada rilis ini. Tidak perlu memasang ZIP patch laser
manual lama. Untuk instalasi/pembaruan, ikuti QUICK_START.md.

## Penggunaan

1. Pilih **Perangkat & Kalibrasi → Laser manual · pengaturan posisi**.
2. Pastikan catu laser sesuai spesifikasi (laser pengguna 3–5 V, memakai 5 V)
   dan SpnEn/D12 mengendalikan SIG modul MOSFET sesuai wiring sebelumnya.
   Firmware harus sudah dikonfigurasi dengan `LASER_PIN = 12`.
3. Klik **Laser ON · atur posisi**. Tunggu pesan **Laser ON**.
4. Atur arah dan fokus garis pada objek/papan matte. Hindari mata dan pantulan.
5. Untuk melihat gambar, tutup guvcview lalu klik **Ambil preview saat laser ON**.
   Ini mengambil satu foto, bukan video live. Ulangi tombol setelah penyesuaian.
   File pengaturan disimpan di `data/alignment_preview`, terpisah dari kalibrasi.
   Guvcview juga boleh dipakai untuk tampilan live selama tidak mengambil
   preview Streamlit; mode laser manual sendiri tidak membuka kamera.
6. Klik **Laser OFF** atau **Laser OFF / Akhiri mode manual** di panel status.
   Tunggu pekerjaan berhenti, lalu lanjutkan foto kalibrasi/scan.

Laser terus menyala tanpa durasi pengaturan tetap selama mode manual aktif dan
halaman pengendali tetap terhubung. Ini bukan pengaturan ON yang disimpan ke
firmware atau bertahan setelah aplikasi dimatikan.

Motor, scan dan pekerjaan lain dikunci selama mode manual. Preview khusus
pengaturan tetap tersedia. OFF tetap dapat ditekan dari halaman lain melalui
panel status. Browser lain boleh meminta OFF, tetapi tidak boleh memperpanjang
sesi ON milik browser yang terputus. Pengaturan port dikunci selama sesi aktif.

## Perilaku komunikasi

Python mempertahankan satu koneksi serial dan mengirim `STAT` setiap sekitar
2 detik. Ini menjaga watchdog firmware 15 detik tanpa menonaktifkannya.
Jika halaman pengendali tidak memperbarui sesi selama 20 detik, Python
mengakhiri mode dan mengirim OFF. Jika proses Python berhenti total, watchdog
firmware berfungsi setelah sekitar 15 detik sejak perintah terakhir, selama
firmware masih berjalan. Tidak ada klaim deteksi daya optik atau pemutusan
daya hardware. Periksa secara visual bahwa laser benar-benar padam.

OFF normal membatalkan loop, mengirim OFF dan menutup serial; jika komunikasi
bermasalah, penutupan dapat memerlukan beberapa detik. Memuat ulang halaman
penuh dapat membuat identitas sesi baru, sehingga sesi lama padam setelah
lease habis; ON tidak dipulihkan otomatis. Sesudah reset/padam tak terduga,
program melaporkan error dan tidak mengirim ON ulang.

## Validasi

Lihat VALIDATION.md untuk pengujian rilis ini. Pengujian memakai perangkat
tiruan; perilaku Arduino, MOSFET dan laser fisik perlu diperiksa pada alat.
