"""
Merekam demo PRGI-RDKMS (video tanpa suara + tangkapan layar langkah kunci).

Jalankan server dengan data awal (python manage.py seed_demo --reset), lalu:
    python scripts/record_demo.py [URL_DASAR] [FOLDER_KELUARAN]

Keluaran: <folder>/video/*.webm, <folder>/shots/*.png, <folder>/boxes.json
"""
import json
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000"
OUT = Path(sys.argv[2] if len(sys.argv) > 2 else "docs/demo")
(OUT / "video").mkdir(parents=True, exist_ok=True)
(OUT / "shots").mkdir(parents=True, exist_ok=True)
W, H = 1280, 800
PASSWORD = "demo12345"
boxes = {}

# Penanda klik dan teks keterangan langkah (agar video tanpa suara tetap jelas)
OVERLAY_JS = """
(() => {
  const css = `#__cap{position:fixed;left:20px;bottom:20px;z-index:99999;max-width:70%;
    background:rgba(16,53,104,.94);color:#fff;font:600 17px/1.4 Arial,sans-serif;padding:12px 18px;
    border-radius:10px;box-shadow:0 6px 20px rgba(0,0,0,.25)}
    #__cap b{color:#FFD66B}
    .__ring{position:fixed;z-index:99998;width:44px;height:44px;margin:-22px 0 0 -22px;border-radius:50%;
    border:4px solid #C62828;background:rgba(198,40,40,.15);pointer-events:none;animation:__p 0.9s ease-out forwards}
    @keyframes __p{0%{transform:scale(.4);opacity:1}100%{transform:scale(1.5);opacity:0}}`;
  function render(){
    const t = sessionStorage.getItem('__cap'); let el = document.getElementById('__cap');
    if (!t) { if (el) el.remove(); return; }
    if (!el) { const st = document.createElement('style'); st.textContent = css; document.head.appendChild(st);
      el = document.createElement('div'); el.id='__cap'; document.body.appendChild(el); }
    el.innerHTML = t;
  }
  window.__setCap = (t) => { if (t) sessionStorage.setItem('__cap', t); else sessionStorage.removeItem('__cap'); render(); };
  window.__ring = (x, y) => { const r = document.createElement('div'); r.className='__ring';
    r.style.left = x+'px'; r.style.top = y+'px'; document.body.appendChild(r); setTimeout(()=>r.remove(), 1000); };
  document.addEventListener('DOMContentLoaded', render);
})();
"""


class Demo:
    def __init__(self, browser, name):
        self.ctx = browser.new_context(viewport={"width": W, "height": H}, device_scale_factor=2,
                                       record_video_dir=str(OUT / "video" / name), record_video_size={"width": W, "height": H},
                                       accept_downloads=True)
        self.ctx.add_init_script(OVERLAY_JS)
        self.page = self.ctx.new_page()
        self.name = name

    def cap(self, text, wait=1600):
        self.page.evaluate("t => window.__setCap(t)", text)
        self.page.wait_for_timeout(wait)

    def goto(self, path, wait=900):
        self.page.goto(BASE + path)
        self.page.wait_for_load_state("networkidle")
        self.page.wait_for_timeout(wait)

    def click(self, selector, wait=1100):
        loc = self.page.locator(selector).first
        loc.scroll_into_view_if_needed()
        b = loc.bounding_box()
        self.page.evaluate("([x,y]) => window.__ring(x,y)", [b["x"] + b["width"] / 2, b["y"] + b["height"] / 2])
        self.page.wait_for_timeout(450)
        loc.click()
        self.page.wait_for_load_state("networkidle")
        self.page.wait_for_timeout(wait)

    def type(self, selector, text):
        loc = self.page.locator(selector).first
        loc.scroll_into_view_if_needed()
        loc.click()
        loc.press_sequentially(text, delay=28)
        self.page.wait_for_timeout(250)

    def login(self, username, label):
        # Ganti keterangan sebelum pindah halaman agar teks langkah sebelumnya tidak terbawa
        if self.page.url.startswith(BASE):
            self.page.evaluate("t => sessionStorage.setItem('__cap', t)", f"Masuk sebagai <b>{label}</b>")
        self.ctx.clear_cookies()
        self.goto("/masuk/", 200)
        self.cap(f"Masuk sebagai <b>{label}</b>", 700)
        self.page.fill("#id_username", username)
        self.page.fill("#id_password", PASSWORD)
        self.click("main button, .login-form button", 900)

    def shot(self, key, targets=()):
        """Tangkapan layar tanpa keterangan, beserta kotak elemen penting (koordinat relatif 0-1)."""
        self.page.evaluate("() => { const c=document.getElementById('__cap'); if(c) c.style.display='none'; }")
        self.page.screenshot(path=str(OUT / "shots" / f"{key}.png"))
        boxes[key] = []
        for sel in targets:
            b = self.page.locator(sel).first.bounding_box()
            if b:
                boxes[key].append([round(b["x"] / W, 4), round(b["y"] / H, 4), round(b["width"] / W, 4), round(b["height"] / H, 4)])
        self.page.evaluate("() => { const c=document.getElementById('__cap'); if(c) c.style.display=''; }")
        print("  shot", key, boxes[key])

    def close(self):
        self.cap(None, 600)
        self.ctx.close()


def alur_a(browser):
    d = Demo(browser, "1_alur_a")
    d.login("bayu", "Bayu Pratama (Peneliti)")
    d.cap("<b>Alur A.</b> Peneliti mendaftarkan dataset baru lewat menu Kelola Aset")
    d.click("nav >> text=Kelola Aset")
    d.click("text=+ Daftarkan dataset")
    d.cap("Kirim formulir kosong: penyimpanan ditolak, pesan muncul di dekat kolom <b>(U-02)</b>")
    d.click("main button.btn-primary", 1500)
    d.shot("A1_validasi", [".field.has-error", ".alert-error"])
    d.cap("Isi metadata dataset, lalu coba pilih klasifikasi <b>Terbuka</b>")
    d.type("#id_judul", "Peta Kerapatan Mangrove Karawang 2026")
    d.type("#id_deskripsi", "Indeks kerapatan mangrove hasil klasifikasi Sentinel-2.")
    d.page.select_option("#id_research", label="RS-01 Pemantauan Mangrove Pesisir Utara Jawa")
    d.type("#id_kata_kunci", "mangrove; pesisir")
    d.page.select_option("#id_format", "GeoTIFF")
    d.page.select_option("#id_sistem_koordinat", "EPSG:32748")
    d.page.select_option("#id_cakupan_wilayah", "Pantai Utara Jawa Barat")
    d.type("#id_resolusi_spasial_m", "10")
    d.page.fill("#id_periode_data_mulai", "2026-01-01")
    d.page.fill("#id_periode_data_selesai", "2026-06-30")
    d.page.select_option("#id_access_class", "Terbuka")
    d.page.wait_for_timeout(500)
    d.click("main button.btn-primary", 1500)
    d.cap("Ditolak: dataset baru belum boleh Terbuka karena metadata masih Draf <b>(T4)</b>", 1800)
    d.page.locator("#id_access_class").scroll_into_view_if_needed()
    d.shot("A2_T4_ditolak", ["#id_access_class", ".field.has-error .field-error"])
    d.page.select_option("#id_access_class", "Terbatas")
    d.cap("Pilih <b>Terbatas</b>, lalu simpan")
    d.click("main button.btn-primary", 1600)
    d.cap("Tersimpan sebagai <b>D-008</b>; metadata berstatus <b>Draf</b> <b>(U-01)</b>", 2000)
    d.shot("A3_tersimpan_draf", [".alert-success", ".subtitle .pill-neutral"])

    d.login("steward", "Data Steward")
    d.cap("<b>Data Steward</b> membuka antrean Kurasi Metadata")
    d.click("nav >> text=Kurasi Metadata")
    d.click("tr:has-text('D-008') >> text=Periksa")
    d.cap("Periksa kelengkapan isian, lalu tetapkan status <b>Valid</b>", 1800)
    d.shot("A4_kurasi", ["table", "#status"])
    d.page.select_option("#status", "Valid")
    d.click("text=Simpan keputusan", 1500)

    d.login("bayu", "Bayu Pratama (pemilik data)")
    d.cap("Pemilik menerima notifikasi bahwa metadata sudah Valid", 1600)
    d.goto("/aset/D-008/")
    d.page.select_option("#id_access_class", "Terbuka")
    d.cap("Sekarang klasifikasi <b>Terbuka</b> diterima <b>(U-03)</b>")
    d.click("form[action$='klasifikasi/'] button", 1600)
    d.shot("A5_terbuka_diterima", [".alert-success", ".subtitle .pill-ok"])
    d.cap("Selesai: aset terdaftar, dikurasi, dan dapat ditemukan peneliti lain", 1800)
    d.close()


def penelusuran(browser):
    d = Demo(browser, "2_penelusuran")
    d.login("agus", "Agus Setiawan (Peneliti)")
    d.cap("<b>Pencarian.</b> Kata kunci “pesisir” dan wilayah Pantai Utara Jawa Barat")
    d.click("nav >> text=Jelajah Aset")
    d.type("#q", "pesisir")
    d.page.select_option("select[name=wilayah]", "Pantai Utara Jawa Barat")
    d.click("text=Cari aset", 1500)
    d.cap("Hasil sama dengan rancangan Tugas 4: D-001, D-005, D-006 <b>(U-04)</b>", 1800)
    d.shot("S1_hasil_cari", ["table"])
    d.click("text=Garis Pantai Hasil Digitasi 2000–2025", 1200)
    d.cap("Detail D-005: metadata, klasifikasi akses, dan status kurasi", 1500)
    d.page.locator("text=Hubungan aset").first.scroll_into_view_if_needed()
    d.page.mouse.wheel(0, 250)
    d.page.wait_for_timeout(600)
    d.cap("Hubungan tercatat: diturunkan dari D-001; aset terkait disertai <b>alasan</b>", 2200)
    d.shot("S2_hubungan", ["text=Diturunkan dari", "text=Aset terkait"])
    d.click("text=Lihat riwayat asal-usul lengkap", 1200)
    d.cap("Riwayat asal-usul: E-101, E-117, E-140 dengan dataset sumber <b>(T5)</b>", 2200)
    d.shot("S3_asal_usul", [".timeline"])
    d.close()


def alur_b(browser):
    d = Demo(browser, "3_alur_b")
    d.login("agus", "Agus Setiawan (pemohon)")
    d.cap("<b>Alur B.</b> Dataset Terbuka (D-001) bisa langsung diunduh tanpa permintaan <b>(T1)</b>")
    d.goto("/aset/D-001/", 1800)
    d.cap("Dataset Rahasia (D-006) perlu persetujuan: ajukan permintaan akses")
    d.goto("/aset/D-006/", 900)
    d.click("text=Minta akses")
    d.type("#id_tujuan", "Kajian abrasi dan perubahan mangrove pantai utara")
    d.click("main button.btn-primary", 1500)
    d.cap("Permintaan terkirim (status Menunggu); pemilik data mendapat notifikasi", 1800)
    d.shot("B1_permintaan_terkirim", [".alert-success", ".subtitle .pill-warn"])

    d.login("bayu", "Bayu Pratama (pemilik D-005)")
    d.cap("Pemilik membuka <b>Permintaan Masuk</b> dan meninjau AR-0005")
    d.click("nav >> text=Permintaan Masuk")
    d.click("tr:has-text('AR-0005') >> text=Tinjau")
    d.page.check("input[value=Disetujui]")
    d.cap("Simpan keputusan <b>tanpa alasan</b>: ditolak <b>(T3)</b>")
    d.click("text=Simpan keputusan", 1600)
    d.shot("B2_T3_alasan_wajib", ["#alasan", ".field.has-error .field-error"])
    d.page.check("input[value=Disetujui]")
    d.type("#alasan", "Tujuan kajian abrasi sesuai; cantumkan sitasi dataset.")
    d.cap("Isi alasan, lalu simpan: keputusan tercatat di jejak audit <b>(T6, U-06)</b>")
    d.click("text=Simpan keputusan", 1800)
    d.shot("B3_disetujui", [".alert-success", "text=Alasan keputusan"])

    d.login("agus", "Agus Setiawan (pemohon)")
    d.cap("Pemohon melihat status <b>Disetujui</b> di Permintaan Saya")
    d.click("nav >> text=Permintaan Saya")
    d.click("tr:has-text('AR-0005') >> text=Detail")
    d.cap("Server memeriksa persetujuan dan batas waktu, lalu memberi tautan 15 menit <b>(U-07)</b>")
    with d.page.expect_download() as dl:
        d.click("main button:has-text('Unduh berkas')", 600)
    dl.value.save_as(str(OUT / "unduhan_contoh.geojson"))
    d.cap("Berkas D-005 berhasil diunduh", 1500)
    d.shot("B4_unduh", ["text=Unduh berkas"])

    d.login("dimas", "Dimas Saputra (akses D-003 sudah lewat batas)")
    d.goto("/aset/D-003/", 900)
    d.cap("Persetujuan lama sudah kedaluwarsa: unduhan ditolak <b>(T7)</b>", 2200)
    d.shot("B5_T7_kedaluwarsa", [".alert-info", "text=Kedaluwarsa"])
    d.close()


def tata_kelola(browser):
    d = Demo(browser, "4_tata_kelola")
    d.login("admin", "Administrator")
    d.cap("<b>Audit Aktivitas.</b> Keputusan Bayu tercatat; catatan tidak bisa diubah atau dihapus")
    d.click("nav >> text=Audit Aktivitas", 2000)
    d.shot("G1_audit", ["table tbody tr"])
    d.login("pimpinan", "Pimpinan")
    d.cap("<b>Ringkasan Riset</b> untuk pimpinan: aset per klasifikasi dan rekap permintaan akses")
    d.click("nav >> text=Ringkasan Riset", 1800)
    d.page.wait_for_timeout(1200)
    d.shot("G2_ringkasan", ["text=Rekap Permintaan Akses Dataset"])
    d.close()


with sync_playwright() as p:
    browser = p.chromium.launch(slow_mo=60)
    for flow in (penelusuran, alur_a, alur_b, tata_kelola):  # pencarian direkam lebih dulu agar hasil sesuai data awal
        print(flow.__name__)
        flow(browser)
    browser.close()
(OUT / "boxes.json").write_text(json.dumps(boxes, indent=1))
print("selesai")
