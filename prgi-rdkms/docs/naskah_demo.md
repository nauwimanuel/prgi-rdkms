# Naskah Rekaman Demo PRGI-RDKMS (± 6–8 menit)

Persiapan sebelum merekam:
1. Jalankan `jalankan.bat` (atau Codespaces). Pastikan data dalam kondisi awal:
   `python manage.py seed_demo --reset`, lalu jalankan ulang server.
2. Perbesar zoom browser ke 110–125% agar tulisan terbaca di rekaman.
3. Siapkan dua jendela browser: satu biasa, satu mode *incognito*, supaya bisa berganti akun cepat.

---

## Bagian 1 — Pembuka (30 detik)
Tampilkan halaman **Masuk**.
> "Ini prototipe PRGI-RDKMS yang kami bangun dari rancangan Praktikum 12: aplikasi web modular monolith
> dengan Django dan basis data relasional. Data yang tampil adalah data ilustrasi dari Tugas 4. Kami
> akan memperagakan dua alur prioritas: pendaftaran aset sampai bisa ditemukan, dan permintaan akses
> dataset terbatas."

## Bagian 2 — Alur A: daftar aset → kurasi → terbuka (3 menit)
1. Masuk sebagai **bayu**. Tunjukkan **Beranda** (tugas, ringkasan, notifikasi).
2. **Kelola Aset → + Daftarkan dataset**. Klik **Simpan** tanpa mengisi apa pun.
   > "Kolom wajib diberi label WAJIB, dan pesan kesalahan muncul di dekat kolom. Ini skenario U-02."
3. Isi formulir (mis. *Peta Kerapatan Mangrove Karawang 2026*, penelitian RS-01, kata kunci
   `mangrove; pesisir`, wilayah Pantai Utara Jawa Barat). Coba pilih klasifikasi **Terbuka** → simpan.
   > "Sistem menolak: dataset baru belum boleh Terbuka karena metadatanya masih Draf (aturan T4)."
4. Ganti ke **Terbatas** → **Simpan**. Tunjukkan halaman detail: metadata **Draf**, hubungan aset.
5. Masuk sebagai **steward** → **Kurasi Metadata** → **Periksa** dataset tadi. Tunjukkan tabel
   kelengkapan. Pilih **Valid** → **Simpan keputusan**.
6. Kembali sebagai **bayu** → buka dataset → ubah klasifikasi ke **Terbuka** → berhasil.
   Tunjukkan notifikasi "Metadata ... dinyatakan Valid".

## Bagian 3 — Pencarian dan penelusuran (1 menit)
1. Masuk sebagai **agus** → **Jelajah Aset** → kata kunci `pesisir`, wilayah *Pantai Utara Jawa Barat*.
   > "Hasilnya D-001, D-005, D-006, sama dengan tampilan yang kami rancang di Tugas 4."
2. Buka **D-005**: tunjukkan metadata, **Hubungan aset** (diturunkan dari D-001), **Aset terkait**
   beserta alasannya, lalu **Lihat riwayat asal-usul** (E-101, E-117, E-140).

## Bagian 4 — Alur B: permintaan akses (2 menit)
1. Masih sebagai **agus**: buka **D-001** (Terbuka) → tidak ada tombol Minta akses, berkas bisa
   langsung diunduh (aturan T1).
2. Buka **Permintaan Saya**: AR-0005 untuk D-005 berstatus **Menunggu**.
3. Masuk sebagai **bayu** → **Permintaan Masuk** → **Tinjau** AR-0005. Pilih **Setujui** tanpa alasan
   → **Simpan keputusan** → ditolak "Alasan keputusan wajib diisi" (T3). Isi alasan → simpan.
4. Masuk sebagai **agus** → **Permintaan Saya** → AR-0005 **Disetujui** → **Unduh berkas** → berkas terunduh.
5. Masuk sebagai **dimas** → buka **D-003** → muncul "Masa akses Anda berakhir ..." (T7).
   Coba **Unduh**: server tetap menolak walaupun tombol disembunyikan.

## Bagian 5 — Tata kelola dan bukti pengujian (1 menit)
1. Masuk sebagai **admin** → **Audit Aktivitas**: keputusan bayu tadi tercatat.
   > "Catatan audit hanya bisa ditambah. Penolakan UPDATE/DELETE dijaga di aplikasi dan trigger basis data."
2. Masuk sebagai **pimpinan** → **Ringkasan Riset**: rekap permintaan akses per dataset.
3. Tutup dengan menjalankan `tes.bat` (atau `python manage.py test -v 2`):
   > "Seluruh 36 uji otomatis, termasuk skenario U-01 sampai U-08 dan aturan T1–T7, lulus."
