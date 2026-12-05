# PRGI-RDKMS — Prototipe

**PRGI Research Data & Knowledge Management System**
Prototipe aplikasi web untuk mencatat, menautkan, menemukan, dan mengatur akses aset riset
Pusat Riset Geoinformatika (PRGI), BRIN.

Tugas Praktikum 13 RPLL — Kelompok 2, Magister Ilmu Komputer IPB University:
Amellia Putri Adelliawan (M0503261007), Anisa Rarasati (M0503261008), Manuel Nauw (M0503261019).

> Semua nama, kode, dan nilai di aplikasi adalah **data ilustrasi** dari Tugas Kelompok 4,
> bukan data PRGI yang sebenarnya.

---

## 1. Cara menjalankan (tanpa perlu paham pemrograman)

### Pilihan A — Windows (paling mudah)

1. Pasang **Python 3.12** dari <https://www.python.org/downloads/>.
   Saat memasang, **centang "Add python.exe to PATH"**.
2. Unduh folder proyek ini (di GitHub: tombol hijau **Code → Download ZIP**), lalu ekstrak.
3. Klik dua kali **`jalankan.bat`**.
   Pertama kali butuh 1–3 menit untuk memasang paket. Browser akan terbuka sendiri ke
   <http://127.0.0.1:8000>. Jika belum terbuka, salin alamat itu ke browser.
4. Untuk berhenti, tutup jendela hitam (Command Prompt).

### Pilihan B — GitHub Codespaces (tanpa memasang apa pun)

1. Buka repositori di GitHub → **Code → Codespaces → Create codespace on main**.
2. Tunggu sampai selesai menyiapkan (±2 menit). Aplikasi berjalan otomatis dan tab
   browser baru terbuka (port 8000).

### Pilihan C — macOS / Linux

```bash
bash jalankan.sh
```

### Akun demo (kata sandi semua akun: `demo12345`)

| Akun | Peran | Cocok untuk mencoba |
|---|---|---|
| `bayu` | Peneliti, pemilik D-001, D-005, D-007 | mendaftarkan dataset, memutuskan permintaan akses AR-0005 |
| `agus` | Peneliti | mencari dataset, mengajukan akses, mengunduh D-002 (akses aktif) |
| `dimas` | Peneliti | contoh akses D-003 yang sudah **kedaluwarsa** (aturan T7) |
| `steward` | Data Steward | memeriksa metadata D-007 (Draf → Valid) |
| `koordinator` | Peneliti + Koordinator Riset | ringkasan riset |
| `pimpinan` | Pimpinan | ringkasan riset dan rekap permintaan akses |
| `admin` | Administrator | daftar pengguna, audit aktivitas, panel admin `/admin-django/` |

Mengembalikan data demo ke kondisi awal: `python manage.py seed_demo --reset`
(di Windows: buka Command Prompt di folder proyek, jalankan `.venv\Scripts\activate` dulu).

---

## 2. Menjalankan pengujian otomatis

- Windows: klik dua kali **`tes.bat`** (setelah `jalankan.bat` pernah dijalankan sekali).
- macOS/Linux/Codespaces: `python manage.py test -v 2`
- Membuat laporan hasil uji: `python scripts/test_report.py` → `docs/hasil_pengujian.md`

Ada 36 uji otomatis:

| Berkas | Isi |
|---|---|
| `tests/test_acceptance.py` | Skenario penerimaan **U-01 s.d. U-08** (Makalah Tugas 13, Tabel 5) lewat antarmuka web |
| `tests/test_rules.py` | Aturan bisnis **T1–T7** (Tugas 4, Tabel 2.6), audit append-only, outbox, rekomendasi, laporan, REST API |
| `tests/test_architecture.py` | Kesesuaian kode dengan aturan arsitektur Praktikum 12 (mencegah erosi arsitektur) |

---

## 3. Fitur yang sudah berjalan

**Alur utama A — pendaftaran aset sampai dapat ditemukan (Store → Discover)**
Form Metadata Dataset dengan label WAJIB dan pesan validasi di dekat kolom → aset tersimpan dengan
metadata **Draf**, provenans "Dibuat", dan catatan audit → Data Steward memeriksa (Valid / Perlu revisi
dengan catatan) → pemilik dapat mengubah klasifikasi menjadi **Terbuka hanya jika metadata Valid (T4)**
→ metadata dipublikasikan ke adaptor RIN tiruan.

**Alur utama B — permintaan akses dataset terbatas (Govern)**
Pengajuan akses (ditolak untuk dataset Terbuka, **T1**) → notifikasi ke pemilik → keputusan hanya oleh
pemilik/Data Steward (**T2**) dan wajib alasan (**T3**) → keputusan dan audit dalam satu transaksi (**T6**)
→ unduhan diperiksa di server, termasuk batas waktu akses (**T7**), lewat tautan sementara 15 menit.

**Pendukung:** Jelajah Aset (kata kunci, topik, wilayah, periode, klasifikasi), hubungan aset (penelitian,
proyek, hasil karya, dataset sumber/turunan), rekomendasi beserta alasannya, riwayat asal-usul (**T5**),
Ringkasan Riset dan Rekap Permintaan Akses (Gambar 3.3 Tugas 4), Audit Aktivitas, notifikasi, daftar
pengguna, REST API (`/api/aset/`, `/api/permintaan-akses/`), tampilan responsif (desktop dan ponsel).

---

## 4. Struktur kode (modular monolith, sesuai Praktikum 12)

```
config/            pengaturan Django dan rute utama
apps/
  identity/        C1  Identitas & Hak Akses   (USER_ACCOUNT, ROLE, USER_ROLE)
  registry/        C2  Registri Peneliti & Unit + C3 Proyek, Penelitian & Pendanaan
  catalog/         C4  Katalog Aset Riset      (RESEARCH_ASSET, DATASET, RESEARCH_OUTPUT, ...)
  curation/        C5  Metadata & Kurasi       (METADATA, METADATA_FIELD)
  provenance/      C6  Provenans               (PROVENANCE_EVENT)
  access/          C7  Tata Kelola Akses       (ACCESS_REQUEST)
  discovery/       C8  Pencarian & Penelusuran + C9 Rekomendasi  (hanya membaca)
  reports/         C10 Ringkasan & Laporan     (hanya membaca)
  audit/           C11 Jejak Audit + tabel outbox peristiwa
  integrations/    C12 Integrasi Eksternal     (adaptor tiruan RIN)
  notifications/   C13 Notifikasi
  shared/          shared kernel: tipe galat aturan bisnis, utilitas spasial
templates/, static/  antarmuka (palet dan pola Praktikum 11)
tests/               uji otomatis
scripts/             tangkapan layar dan laporan uji
```

Aturan yang dijaga: setiap modul punya **`services.py` sebagai facade**; perubahan data hanya lewat
facade; modul C8–C10 hanya membaca; hanya C12 yang boleh menghubungi sistem luar. Aturan ini
diperiksa otomatis oleh `tests/test_architecture.py`.

---

## 5. Perbedaan dari rancangan (penyederhanaan prototipe)

| Rancangan (P12) | Prototipe ini | Alasan |
|---|---|---|
| React SPA | Template Django (HTML dirender server) | Satu proses, mudah dijalankan; REST API tetap tersedia |
| PostgreSQL + PostGIS, kolom GEOMETRY + GiST | SQLite bawaan; cakupan wilayah sebagai *bounding box* | Tidak perlu memasang server basis data. PostgreSQL 16 sudah diuji (lihat di bawah) |
| Celery + Redis worker | Outbox diproses setelah transaksi berhasil, atau `python manage.py process_outbox` | Tidak perlu Redis |
| SSO BRIN, data kepegawaian, RIN, ORCID, DOI | Login lokal + adaptor RIN tiruan yang mencatat `SyncLog` | Akses API BRIN belum tersedia |
| Pencarian semantik / knowledge graph | Pencarian kata kunci + rekomendasi berbasis relasi tercatat | Validasi ontologi belum dilakukan |

**Memakai PostgreSQL (opsional):** pasang `psycopg[binary]`, buat basis data, lalu set variabel
lingkungan `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_HOST`, `POSTGRES_PORT`
sebelum `migrate`. Seluruh uji juga lulus di PostgreSQL 16.

---

## 6. Teknologi

Python 3.12+, Django 5.1, Django REST Framework 3.15, SQLite/PostgreSQL 16, Playwright (opsional, untuk
`scripts/capture_screenshots.py`).
