"""
Uji penerimaan U-01 s.d. U-08 (Makalah Tugas 13, Tabel 5).

Setiap uji dijalankan dari sisi pengguna lewat antarmuka web (HTTP), lalu
hasilnya diperiksa juga di basis data. Nama metode diawali ID skenario agar
mudah ditelusuri ke kebutuhan F-01 s.d. F-06.
"""
from datetime import timedelta
from unittest import mock

from django.utils import timezone

from apps.access.models import AccessRequest
from apps.audit.models import AuditLog, OutboxEvent
from apps.curation import services as curation
from apps.registry.models import Research

from .base import DemoDataTestCase


def dataset_form(**overrides):
    data = {
        "judul": "Peta Kerapatan Mangrove Karawang 2026",
        "deskripsi": "Indeks kerapatan mangrove hasil klasifikasi Sentinel-2.",
        "research": Research.objects.get(kode_penelitian="RS-01").pk,
        "kata_kunci": "mangrove; pesisir",
        "format": "GeoTIFF",
        "sistem_koordinat": "EPSG:32748",
        "cakupan_wilayah": "Pantai Utara Jawa Barat",
        "resolusi_spasial_m": "10",
        "periode_data_mulai": "2026-01-01",
        "periode_data_selesai": "2026-06-30",
        "access_class": "Terbatas",
        "lisensi": "CC BY 4.0",
    }
    data.update(overrides)
    return data


class U01_DaftarAset(DemoDataTestCase):
    def test_U01_daftar_aset_metadata_lengkap_tersimpan_sebagai_draf(self):
        """U-01 (F-01): aset tersimpan, tertaut ke penelitian asal, metadata berstatus Draf."""
        self.login("bayu")
        resp = self.client.post("/kelola/dataset-baru/", dataset_form())
        asset = self.asset("D-008")
        self.assertRedirects(resp, "/aset/D-008/")
        self.assertEqual(asset.research.kode_penelitian, "RS-01")
        self.assertEqual(curation.latest(asset).status_validasi, "Draf")
        self.assertEqual(asset.dataset.provenance_events.count(), 1)  # T5
        self.assertTrue(AuditLog.objects.filter(aksi="Daftar aset", id_objek=str(asset.pk)).exists())
        self.assertTrue(OutboxEvent.objects.filter(event_type="AssetRegistered").exists())


class U02_KolomWajibKosong(DemoDataTestCase):
    def test_U02_kolom_wajib_kosong_ditolak_dan_kolom_ditunjukkan(self):
        """U-02 (F-01): penyimpanan ditolak; kolom yang perlu dilengkapi ditandai."""
        self.login("bayu")
        before = self._count()
        resp = self.client.post("/kelola/dataset-baru/", dataset_form(judul="", kata_kunci=""))
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(self._count(), before)
        form = resp.context["form"]
        self.assertIn("judul", form.errors)
        self.assertIn("kata_kunci", form.errors)
        self.assertContains(resp, "Kolom ini wajib diisi.")

    def test_U02b_periode_tidak_valid_ditolak_dengan_pesan_di_kolom(self):
        """U-02 (aturan domain): tanggal akhir lebih awal dari tanggal mulai ditolak."""
        self.login("bayu")
        resp = self.client.post("/kelola/dataset-baru/", dataset_form(periode_data_selesai="2025-01-01"))
        self.assertIn("periode_data_selesai", resp.context["form"].errors)

    def _count(self):
        from apps.catalog.models import ResearchAsset
        return ResearchAsset.objects.count()


class U03_TerbukaSetelahValid(DemoDataTestCase):
    def test_U03_terbuka_ditolak_saat_draf_lalu_diterima_setelah_valid(self):
        """U-03 (F-02, T4): Terbuka ditolak saat metadata Draf, diterima setelah Valid."""
        asset = self.asset("D-007")
        self.login("bayu")
        self.client.post(f"/aset/{asset.kode_aset}/klasifikasi/", {"access_class": "Terbuka"})
        asset.refresh_from_db()
        self.assertEqual(asset.access_class, "Terbatas")

        self.login("steward")
        self.client.post(f"/kurasi/{asset.kode_aset}/", {"status": "Valid", "catatan": ""})
        self.assertEqual(curation.latest(asset).status_validasi, "Valid")

        self.login("bayu")
        resp = self.client.post(f"/aset/{asset.kode_aset}/klasifikasi/", {"access_class": "Terbuka"}, follow=True)
        asset.refresh_from_db()
        self.assertEqual(asset.access_class, "Terbuka")
        self.assertContains(resp, "diubah menjadi Terbuka")

    def test_U03b_peran_tidak_berwenang_tidak_bisa_mengubah_klasifikasi(self):
        """U-03: peneliti lain (bukan pemilik) tidak dapat mengubah klasifikasi."""
        self.login("agus")
        self.client.post("/aset/D-005/klasifikasi/", {"access_class": "Rahasia"})
        self.assertEqual(self.asset("D-005").access_class, "Terbatas")


class U04_Pencarian(DemoDataTestCase):
    def test_U04_hasil_relevan_sesuai_hak_akses(self):
        """U-04 (F-03): pencarian 'pesisir' + wilayah memberi hasil seperti Gambar 3.1 Tugas 4."""
        self.login("agus")
        resp = self.client.get("/jelajah/", {"q": "pesisir", "wilayah": "Pantai Utara Jawa Barat"})
        kode = [a.kode_aset for a in resp.context["results"]]
        self.assertEqual(kode, ["D-001", "D-005", "D-006"])
        # D-007 cocok tetapi metadatanya masih Draf, jadi tidak tampil bagi peneliti lain
        self.assertNotIn("D-007", kode)

    def test_U04b_pemilik_melihat_aset_draf_miliknya(self):
        self.login("bayu")
        resp = self.client.get("/jelajah/", {"q": "metana"})
        self.assertEqual([a.kode_aset for a in resp.context["results"]], ["D-007"])

    def test_U04c_pencarian_tanpa_hasil_memberi_pesan_jelas(self):
        self.login("agus")
        resp = self.client.get("/jelajah/", {"q": "vulkanologi"})
        self.assertEqual(len(resp.context["results"]), 0)
        self.assertContains(resp, "Tidak ada aset yang cocok.")


class U05_AksesDatasetTerbuka(DemoDataTestCase):
    def test_U05_pengajuan_ke_dataset_terbuka_ditolak_T1(self):
        """U-05 (F-04, T1): pengajuan akses ke dataset Terbuka ditolak."""
        self.login("agus")
        before = AccessRequest.objects.count()
        resp = self.client.post("/aset/D-001/minta-akses/", {
            "jenis_akses": "Unduh", "tujuan": "Analisis mangrove pantai utara",
            "batas_waktu_akses": (timezone.localdate() + timedelta(days=30)).isoformat()})
        self.assertEqual(AccessRequest.objects.count(), before)
        self.assertContains(resp, "berklasifikasi Terbuka")


class U06_KeputusanWajibAlasan(DemoDataTestCase):
    def test_U06_keputusan_tanpa_alasan_ditolak_lalu_sah_dan_teraudit(self):
        """U-06 (F-04, F-05, T3, T6): tanpa alasan ditolak; keputusan sah tersimpan dan tercatat di audit."""
        req = AccessRequest.objects.get(status_permintaan="Diajukan", dataset__asset__kode_aset="D-005")
        self.login("bayu")
        resp = self.client.post(f"/permintaan/{req.pk}/", {"status": "Disetujui", "alasan": ""})
        req.refresh_from_db()
        self.assertEqual(req.status_permintaan, "Diajukan")
        self.assertContains(resp, "Alasan keputusan wajib diisi.")

        self.client.post(f"/permintaan/{req.pk}/", {"status": "Disetujui", "alasan": "Tujuan kajian abrasi sesuai."})
        req.refresh_from_db()
        self.assertEqual(req.status_permintaan, "Disetujui")
        self.assertEqual(req.pemutus.username, "bayu")
        self.assertTrue(AuditLog.objects.filter(aksi="Putuskan akses", id_objek=str(req.pk), user__username="bayu").exists())

    def test_U06b_bukan_pemilik_tidak_boleh_memutuskan_T2(self):
        req = AccessRequest.objects.get(status_permintaan="Diajukan", dataset__asset__kode_aset="D-005")
        self.login("dimas")
        resp = self.client.post(f"/permintaan/{req.pk}/", {"status": "Disetujui", "alasan": "coba"})
        self.assertEqual(resp.status_code, 403)
        req.refresh_from_db()
        self.assertEqual(req.status_permintaan, "Diajukan")


class U07_PemeriksaanUnduhan(DemoDataTestCase):
    def test_U07_akses_aktif_mendapat_tautan_dan_berkas(self):
        """U-07 (F-06): pemohon dengan persetujuan aktif mendapat tautan sementara."""
        self.login("agus")  # AR-0001 D-002 disetujui, masih berlaku
        resp = self.client.post("/aset/D-002/unduh/")
        self.assertEqual(resp.status_code, 302)
        self.assertIn("/unduh/", resp.url)
        file_resp = self.client.get(resp.url)
        self.assertEqual(file_resp.status_code, 200)
        self.assertIn("attachment", file_resp["Content-Disposition"])

    def test_U07_akses_kedaluwarsa_ditolak_T7(self):
        """U-07 (F-06, T7): persetujuan yang sudah lewat batas waktu tidak bisa dipakai."""
        self.login("dimas")  # AR-0003 D-003 disetujui tetapi sudah kedaluwarsa
        resp = self.client.post("/aset/D-003/unduh/")
        self.assertEqual(resp.status_code, 403)
        self.assertContains(resp, "Masa akses Anda berakhir", status_code=403)

    def test_U07_akun_lain_tanpa_persetujuan_ditolak(self):
        self.login("koordinator")
        resp = self.client.post("/aset/D-002/unduh/")
        self.assertEqual(resp.status_code, 403)

    def test_U07_tautan_milik_akun_lain_tidak_bisa_dipakai(self):
        self.login("agus")
        url = self.client.post("/aset/D-002/unduh/").url
        self.login("koordinator")
        self.assertEqual(self.client.get(url).status_code, 403)


class U08_KegagalanAudit(DemoDataTestCase):
    def test_U08_keputusan_dibatalkan_jika_audit_gagal(self):
        """U-08 (F-05, T6): jika pencatatan audit gagal, keputusan tidak tersimpan (atomik)."""
        req = AccessRequest.objects.get(status_permintaan="Diajukan", dataset__asset__kode_aset="D-005")
        self.login("bayu")
        with mock.patch("apps.audit.services.AuditLog.objects.create", side_effect=RuntimeError("disk penuh")):
            with self.assertRaises(RuntimeError):
                self.client.post(f"/permintaan/{req.pk}/", {"status": "Disetujui", "alasan": "Tujuan sesuai."})
        req.refresh_from_db()
        self.assertEqual(req.status_permintaan, "Diajukan")
        self.assertIsNone(req.tgl_keputusan)
        self.assertFalse(OutboxEvent.objects.filter(event_type="AccessDecided").exists())
