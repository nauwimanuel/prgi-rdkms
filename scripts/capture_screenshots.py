"""
Mengambil tangkapan layar aplikasi yang sedang berjalan (bukti implementasi
untuk laporan). Jalankan server dulu, lalu:

    python scripts/capture_screenshots.py [URL_DASAR] [FOLDER_KELUARAN]

Membutuhkan: pip install playwright && playwright install chromium
"""
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000"
OUT = Path(sys.argv[2] if len(sys.argv) > 2 else "docs/screenshots")
OUT.mkdir(parents=True, exist_ok=True)
PASSWORD = "demo12345"


def login(page, username):
    page.context.clear_cookies()
    page.goto(f"{BASE}/masuk/")
    page.fill("#id_username", username)
    page.fill("#id_password", PASSWORD)
    page.click("button[type=submit]")
    page.wait_for_load_state("networkidle")


def shot(page, name, full=False):
    page.screenshot(path=str(OUT / f"{name}.png"), full_page=full)
    print("  ", name)


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=1.5)
        page = ctx.new_page()

        page.goto(f"{BASE}/masuk/")
        shot(page, "01_login")

        # Alur A: pendaftaran aset -> kurasi -> dapat ditemukan
        login(page, "bayu")
        shot(page, "02_beranda_peneliti")
        page.goto(f"{BASE}/kelola/dataset-baru/")
        page.click("main button.btn-primary")  # kirim kosong -> pesan validasi (U-02)
        shot(page, "03_form_validasi_kosong", full=True)
        page.goto(f"{BASE}/aset/D-007/")
        page.select_option("#id_access_class", "Terbuka")
        page.click("form[action$='klasifikasi/'] button")
        shot(page, "04_T4_terbuka_ditolak")

        login(page, "steward")
        page.goto(f"{BASE}/kurasi/")
        shot(page, "05_antrean_kurasi")
        page.goto(f"{BASE}/kurasi/D-007/")
        shot(page, "06_pemeriksaan_metadata", full=True)

        # Pencarian (U-04) seperti Gambar 3.1 Tugas 4
        login(page, "agus")
        page.goto(f"{BASE}/jelajah/?q=pesisir&wilayah=Pantai+Utara+Jawa+Barat")
        shot(page, "07_jelajah_aset")
        page.goto(f"{BASE}/aset/D-005/")
        shot(page, "08_detail_dataset", full=True)
        page.goto(f"{BASE}/aset/D-005/asal-usul/")
        shot(page, "09_riwayat_asal_usul")
        page.goto(f"{BASE}/aset/D-001/minta-akses/")
        page.fill("#id_tujuan", "Analisis mangrove pantai utara")
        page.click("main button.btn-primary")
        shot(page, "10_T1_dataset_terbuka")
        page.goto(f"{BASE}/permintaan/saya/")
        shot(page, "11_permintaan_saya")

        # Alur B: keputusan pemilik
        login(page, "bayu")
        page.goto(f"{BASE}/permintaan/masuk/")
        shot(page, "12_permintaan_masuk")
        page.click("text=Tinjau")
        page.check("input[value=Disetujui]")
        page.click("text=Simpan keputusan")
        shot(page, "13_T3_alasan_wajib")

        # Unduhan kedaluwarsa (T7)
        login(page, "dimas")
        page.goto(f"{BASE}/aset/D-003/")
        shot(page, "14_T7_akses_kedaluwarsa")

        login(page, "pimpinan")
        page.goto(f"{BASE}/ringkasan/")
        shot(page, "15_ringkasan_riset", full=True)

        login(page, "admin")
        page.goto(f"{BASE}/audit/")
        shot(page, "16_audit_aktivitas")

        ctx_m = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2)
        pm = ctx_m.new_page()
        login(pm, "agus")
        pm.goto(f"{BASE}/jelajah/?q=longsor")
        shot(pm, "17_tampilan_ponsel")
        browser.close()


if __name__ == "__main__":
    main()
