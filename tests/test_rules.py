"""
Uji unit aturan bisnis T1-T7 (Tugas 4, Tabel 2.6), jejak audit, outbox,
rekomendasi, laporan, dan REST API.
"""
from datetime import timedelta

from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.access import services as access
from apps.access.models import AccessRequest
from apps.audit import services as audit
from apps.audit.models import AppendOnlyError, AuditLog
from apps.catalog import services as catalog
from apps.curation import services as curation
from apps.discovery import services as discovery
from apps.integrations.models import SyncLog
from apps.notifications.models import Notification
from apps.reports import services as reports
from apps.shared.errors import BusinessRuleError, PermissionDenied

from .base import DemoDataTestCase


class AturanBisnisTest(DemoDataTestCase):
    def test_T1_dataset_terbuka_tidak_memerlukan_permintaan(self):
        with self.assertRaises(BusinessRuleError) as cm:
            access.submit_request(self.user("agus"), self.asset("D-004").dataset, "Analisis longsor regional",
                                  timezone.localdate() + timedelta(days=10))
        self.assertEqual(cm.exception.code, "T1")

    def test_T2_keputusan_hanya_oleh_pemilik_atau_steward(self):
        req = AccessRequest.objects.get(status_permintaan="Diajukan")
        with self.assertRaises(PermissionDenied):
            access.decide(self.user("agus"), req, "Disetujui", "setuju sendiri")
        access.decide(self.user("steward"), req, "Ditolak", "Data Steward: dataset sedang direvisi.")
        self.assertEqual(req.status_permintaan, "Ditolak")

    def test_T3_keputusan_wajib_alasan_dan_dijaga_constraint_basis_data(self):
        req = AccessRequest.objects.get(status_permintaan="Diajukan")
        with self.assertRaises(BusinessRuleError) as cm:
            access.decide(self.user("bayu"), req, "Disetujui", "   ")
        self.assertEqual(cm.exception.code, "T3")
        # Lapisan kedua: CHECK constraint menolak keputusan tanpa alasan meski aplikasi dilewati.
        req.status_permintaan, req.tgl_keputusan, req.alasan_keputusan = "Disetujui", timezone.now(), ""
        with self.assertRaises(IntegrityError), transaction.atomic():
            req.save()

    def test_T4_terbuka_hanya_jika_metadata_valid(self):
        with self.assertRaises(BusinessRuleError) as cm:
            catalog.change_access_class(self.user("bayu"), self.asset("D-007"), "Terbuka")
        self.assertEqual(cm.exception.code, "T4")

    def test_T5_setiap_perubahan_dataset_tercatat_provenans(self):
        asset = self.asset("D-005")
        before = asset.dataset.provenance_events.count()
        catalog.update_dataset(self.user("bayu"), asset, {"deskripsi": "Deskripsi diperbarui."})
        catalog.change_access_class(self.user("bayu"), asset, "Rahasia")
        self.assertEqual(asset.dataset.provenance_events.count(), before + 2)

    def test_T6_keputusan_akses_tercatat_di_audit(self):
        req = AccessRequest.objects.get(status_permintaan="Diajukan")
        n = AuditLog.objects.filter(aksi="Putuskan akses").count()
        access.decide(self.user("bayu"), req, "Disetujui", "Sesuai tujuan.")
        self.assertEqual(AuditLog.objects.filter(aksi="Putuskan akses").count(), n + 1)

    def test_T7_akses_berakhir_sesuai_batas_waktu(self):
        ds = self.asset("D-002").dataset
        ok, _ = access.download_permission(self.user("agus"), ds)
        self.assertTrue(ok)
        AccessRequest.objects.filter(pemohon__username="agus", dataset=ds).update(
            batas_waktu_akses=timezone.localdate() - timedelta(days=1))
        ok, reason = access.download_permission(self.user("agus"), ds)
        self.assertFalse(ok)
        self.assertIn("berakhir", reason)


class JejakAuditTest(DemoDataTestCase):
    def test_audit_tidak_bisa_diubah_atau_dihapus(self):
        log = AuditLog.objects.first()
        log.aksi = "diubah"
        with self.assertRaises(AppendOnlyError):
            log.save()
        with self.assertRaises(AppendOnlyError):
            log.delete()
        with self.assertRaises(AppendOnlyError):
            AuditLog.objects.filter(pk=log.pk).update(aksi="x")
        with self.assertRaises(AppendOnlyError):
            AuditLog.objects.all().delete()

    def test_basis_data_menolak_update_dan_delete_langsung(self):
        """Walaupun aplikasi dilewati (SQL langsung), trigger basis data menolak perubahan."""
        from django.db import DatabaseError, connection
        log = AuditLog.objects.first()
        for sql in ("UPDATE audit_log SET aksi = 'x' WHERE id = %s", "DELETE FROM audit_log WHERE id = %s"):
            with self.assertRaises(DatabaseError), transaction.atomic(), connection.cursor() as cur:
                cur.execute(sql, [log.pk])
        self.assertTrue(AuditLog.objects.filter(pk=log.pk).exists())


class OutboxTest(DemoDataTestCase):
    def test_outbox_menghasilkan_notifikasi_dan_publikasi_rin(self):
        bayu, steward = self.user("bayu"), self.user("steward")
        asset = self.asset("D-007")
        curation.review(steward, curation.latest(asset), "Valid")
        catalog.change_access_class(bayu, asset, "Terbuka")
        processed = audit.process_pending()
        self.assertEqual(processed, 2)
        self.assertTrue(Notification.objects.filter(user=bayu, pesan__contains="dinyatakan Valid").exists())
        self.assertTrue(SyncLog.objects.filter(sistem="RIN", aksi__contains="D-007").exists())

    def test_perlu_revisi_wajib_catatan(self):
        with self.assertRaises(BusinessRuleError):
            curation.review(self.user("steward"), curation.latest(self.asset("D-007")), "Perlu_revisi", "")

    def test_hanya_steward_yang_dapat_mengkurasi(self):
        with self.assertRaises(PermissionDenied):
            curation.review(self.user("bayu"), curation.latest(self.asset("D-007")), "Valid")


class DiscoveryReportTest(DemoDataTestCase):
    def test_rekomendasi_disertai_alasan(self):
        recs = discovery.recommend(self.user("agus"), self.asset("D-005"))
        kode = {a.kode_aset: r for a, r in recs}
        self.assertIn("D-001", kode)  # sumber provenans + topik sama
        self.assertTrue(any("tertaut langsung" in r for r in kode["D-001"]))

    def test_rekap_permintaan_akses_sama_dengan_gambar_3_3(self):
        from datetime import date
        rows, total = reports.access_recap(date(2026, 9, 1), date(2026, 10, 31))
        d002 = next(r for r in rows if r["kode"] == "D-002")
        self.assertEqual((d002["diajukan"], d002["disetujui"], d002["ditolak"]), (3, 2, 1))
        self.assertEqual(d002["rata_hari"], 3.3)
        self.assertEqual((total["diajukan"], total["disetujui"], total["ditolak"], total["menunggu"]), (7, 4, 2, 1))
        self.assertEqual(total["rata_hari"], 3.3)


class ApiTest(DemoDataTestCase):
    def test_api_memerlukan_login(self):
        self.assertEqual(self.client.get("/api/aset/").status_code, 403)

    def test_api_pencarian_dan_detail(self):
        self.login("agus")
        data = self.client.get("/api/aset/", {"q": "longsor"}).json()
        self.assertEqual({a["kode"] for a in data["hasil"]}, {"D-003", "D-004", "O-002"})
        detail = self.client.get("/api/aset/D-004/").json()
        self.assertEqual(detail["metadata"]["dublin_core"]["dc:identifier"], "D-004")

    def test_api_alur_permintaan_akses(self):
        self.login("koordinator")
        batas = (timezone.localdate() + timedelta(days=30)).isoformat()
        r = self.client.post("/api/permintaan-akses/", {"dataset": "D-003", "tujuan": "Analisis lereng pesisir selatan",
                                                         "batas_waktu_akses": batas}, content_type="application/json")
        self.assertEqual(r.status_code, 201)
        rid = r.json()["id"]
        t1 = self.client.post("/api/permintaan-akses/", {"dataset": "D-004", "tujuan": "Analisis longsor regional",
                                                          "batas_waktu_akses": batas}, content_type="application/json")
        self.assertEqual((t1.status_code, t1.json()["aturan"]), (400, "T1"))
        self.login("hendra")
        r = self.client.post(f"/api/permintaan-akses/{rid}/keputusan/", {"status": "Disetujui", "alasan": "Sesuai."},
                             content_type="application/json")
        self.assertEqual(r.json()["status"], "Disetujui")
        self.login("koordinator")
        link = self.client.post("/api/aset/D-003/tautan-unduh/").json()
        self.assertIn("/unduh/", link["url"])
