"""
Mengisi basis data dengan data ilustrasi (dummy) untuk demonstrasi.

Sumber data: tabel hasil pengamatan lapang dan kajian dokumen pada Tugas
Kelompok 4 (Tabel 3.1-3.4, Gambar 3.1-3.4). Semua nama, kode, dan nilai
adalah data ilustrasi, bukan data PRGI yang sebenarnya.

Pemakaian:  python manage.py seed_demo          (hanya jika basis data masih kosong)
            python manage.py seed_demo --reset  (hapus semua data lalu isi ulang)
"""
from datetime import date, datetime, timedelta
from decimal import Decimal

from django.conf import settings
from django.core.management import call_command
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from apps.access.models import AccessRequest
from apps.audit import services as audit
from apps.catalog import services as catalog
from apps.catalog.models import Contribution, Dataset, DatasetOutput, ResearchAsset, ResearchOutput
from apps.curation.models import Metadata, MetadataField
from apps.identity.models import Role, UserAccount, UserRole
from apps.provenance import services as provenance
from apps.registry.models import (Collaboration, Funding, PartnerInstitution, Project, ProjectMember, Research,
                                  ResearchMember, ResearchTopic, Researcher, ResearcherExpertise, Unit)
from apps.shared.geo import WILAYAH

PASSWORD = "demo12345"


def dt(d, hour=9):
    return timezone.make_aware(datetime(d.year, d.month, d.day, hour, 0))


class Command(BaseCommand):
    help = "Mengisi data demo (ilustrasi) berdasarkan Tugas Kelompok 4."

    def add_arguments(self, parser):
        parser.add_argument("--reset", action="store_true", help="Hapus semua data lalu isi ulang.")

    def handle(self, *args, **opts):
        if opts["reset"]:
            self.reset_database()
        elif Unit.objects.exists():
            self.stdout.write("Data demo sudah ada. Pakai --reset untuk mengisi ulang.")
            return
        settings.OUTBOX_PROCESS_ON_COMMIT = False  # notifikasi data awal tidak perlu dikirim
        with transaction.atomic():
            self.seed()
        from apps.audit.models import OutboxEvent
        OutboxEvent.objects.filter(diproses_pada__isnull=True).update(diproses_pada=timezone.now())
        self.make_files()
        self.stdout.write(self.style.SUCCESS(
            f"Data demo siap. Masuk dengan salah satu akun (kata sandi: {PASSWORD}): "
            "bayu, agus, dimas, steward, koordinator, pimpinan, admin"))

    def reset_database(self):
        """Mengosongkan basis data. Jejak audit sengaja tidak bisa dihapus baris per baris
        (trigger append-only), jadi SQLite dibuat ulang dan PostgreSQL memakai TRUNCATE."""
        from pathlib import Path

        from django.db import connection

        if connection.vendor == "sqlite":
            db_path = Path(connection.settings_dict["NAME"])
            connection.close()
            if db_path.exists():
                db_path.unlink()
            call_command("migrate", verbosity=0)
        else:
            call_command("flush", interactive=False, verbosity=0)

    # ------------------------------------------------------------------
    def seed(self):
        today = timezone.localdate()
        roles = {name: Role.objects.create(nama_peran=name, cakupan=c) for name, c in [
            (Role.PENELITI, "Aset milik sendiri dan aset yang dapat ditemukan"),
            (Role.DATA_STEWARD, "Seluruh aset PRGI"),
            (Role.KOORDINATOR, "Kelompok riset"),
            (Role.ADMINISTRATOR, "Akun, peran, dan audit"),
            (Role.PIMPINAN, "Ringkasan seluruh PRGI"),
        ]}

        # --- Unit (Tabel 3.1-3.3) ---
        pj = Unit.objects.create(kode_unit="KR-PJ", nama_unit="KR Penginderaan Jauh")
        sig = Unit.objects.create(kode_unit="KR-SIG", nama_unit="KR Sains Informasi Geografis")
        kg = Unit.objects.create(kode_unit="KR-KG", nama_unit="KR Kebencanaan Geospasial")

        # --- Peneliti (Tabel 3.2) ---
        people = {}
        for key, nip, nama, unit, jab, keahlian in [
            ("bayu", "198705142012121003", "Bayu Pratama", pj, "Peneliti Ahli Madya", ["penginderaan jauh", "pesisir"]),
            ("sari", "199002282015032001", "Sari Wulandari", pj, "Peneliti Ahli Muda", ["mangrove", "survei lapangan"]),
            ("dimas", "199306102019031004", "Dimas Saputra", pj, "Peneliti Ahli Pertama", ["SIG", "pemodelan spasial"]),
            ("rina", "198811052014022002", "Rina Kartikasari", sig, "Peneliti Ahli Madya", ["tutupan lahan", "klasifikasi citra"]),
            ("maya", "199401192020122005", "Maya Putri", sig, "Peneliti Ahli Pertama", ["pembelajaran mesin"]),
            ("hendra", "198203302008011006", "Hendra Gunawan", kg, "Peneliti Ahli Utama", ["longsor", "topografi"]),
            ("nur", "199507072021012003", "Nur Aisyah", kg, "Peneliti Ahli Pertama", ["kebencanaan"]),
            ("agus", "199112092018011002", "Agus Setiawan", kg, "Peneliti Ahli Muda", ["abrasi", "perubahan lahan"]),
            ("koordinator", "198009172006041001", "Teguh Santoso", pj, "Peneliti Ahli Utama", ["geoinformatika"]),
        ]:
            r = Researcher.objects.create(nip=nip, nama_lengkap=nama, unit=unit, jabatan_fungsional=jab,
                                          email=f"{key}@contoh.brin.go.id")
            for k in keahlian:
                ResearcherExpertise.objects.create(researcher=r, bidang_keahlian=k)
            people[key] = r

        users = {}

        def account(username, researcher=None, first="", last="", role_names=(Role.PENELITI,), staff=False):
            u = UserAccount.objects.create_user(username=username, password=PASSWORD, researcher=researcher,
                                                first_name=first, last_name=last, is_staff=staff, is_superuser=staff)
            for rn in role_names:
                UserRole.objects.create(user=u, role=roles[rn], tgl_berlaku=date(2026, 1, 5))
            users[username] = u
            return u

        for key in ("bayu", "sari", "dimas", "rina", "maya", "hendra", "nur", "agus"):
            account(key, people[key])
        account("koordinator", people["koordinator"], role_names=(Role.PENELITI, Role.KOORDINATOR))
        account("steward", first="Lestari", last="Handayani (Data Steward)", role_names=(Role.DATA_STEWARD,))
        account("pimpinan", first="Hadi", last="Wijaya (Kepala PRGI)", role_names=(Role.PIMPINAN,))
        account("admin", first="Admin", last="TI PRGI", role_names=(Role.ADMINISTRATOR,), staff=True)

        # --- Proyek, pendanaan, mitra (Tabel 3.4) ---
        p1 = Project.objects.create(kode_proyek="P-2025-01", judul="Pemantauan Wilayah Pesisir Berbasis Penginderaan Jauh",
                                    tgl_mulai=date(2025, 1, 6), tgl_selesai=date(2027, 12, 31))
        p2 = Project.objects.create(kode_proyek="P-2025-02", judul="Basis Data Geospasial Kebencanaan Jawa Barat",
                                    tgl_mulai=date(2025, 2, 3), tgl_selesai=date(2027, 6, 30))
        p3 = Project.objects.create(kode_proyek="P-2026-01", judul="Atlas Digital Risiko Banjir",
                                    tgl_mulai=date(2026, 1, 12), tgl_selesai=date(2026, 12, 31))
        Funding.objects.create(project=p1, skema="Rumah Program", pemberi_dana="BRIN", nomor_kontrak="RP-2025-0101",
                               nilai_dana=Decimal("450000000"), tgl_mulai=date(2025, 1, 6), tgl_selesai=date(2025, 12, 31))
        Funding.objects.create(project=p2, skema="RIIM", pemberi_dana="LPDP", nomor_kontrak="RIIM-2025-0207",
                               nilai_dana=Decimal("600000000"), tgl_mulai=date(2025, 2, 3), tgl_selesai=date(2026, 12, 31))
        Funding.objects.create(project=p3, skema="Rumah Program", pemberi_dana="BRIN", nomor_kontrak="RP-2026-0112",
                               nilai_dana=Decimal("300000000"), tgl_mulai=date(2026, 1, 12), tgl_selesai=date(2026, 12, 31))
        upn = PartnerInstitution.objects.create(nama_institusi="Universitas Pesisir Nusantara", jenis_institusi="Universitas", negara="Indonesia")
        oml = PartnerInstitution.objects.create(nama_institusi="Ocean Mapping Lab", jenis_institusi="Laboratorium riset", negara="Jepang")
        psb = PartnerInstitution.objects.create(nama_institusi="Pusat Studi Bencana Parahyangan", jenis_institusi="Pusat studi", negara="Indonesia")
        Collaboration.objects.create(project=p1, institution=upn, tgl_mulai=date(2025, 3, 1), peran_mitra="Validasi lapangan", nomor_pks="PKS-018/2025")
        Collaboration.objects.create(project=p1, institution=oml, tgl_mulai=date(2025, 4, 1), peran_mitra="Pengolahan citra", nomor_pks="PKS-021/2025")
        Collaboration.objects.create(project=p2, institution=psb, tgl_mulai=date(2025, 3, 15), peran_mitra="Data lapangan", nomor_pks="PKS-030/2025")

        # --- Penelitian dan anggota (Tabel 3.2) ---
        def research(kode, judul, project, topics, members, abstrak, tkt):
            r = Research.objects.create(kode_penelitian=kode, judul=judul, project=project, abstrak=abstrak,
                                        tgl_mulai=project.tgl_mulai, tkt=tkt)
            for t in topics:
                ResearchTopic.objects.create(research=r, topik=t)
            for key, peran in members:
                ResearchMember.objects.create(research=r, researcher=people[key], peran_dalam_penelitian=peran)
                ProjectMember.objects.get_or_create(project=project, researcher=people[key],
                                                    defaults={"peran_dalam_proyek": "Ketua" if peran == "Ketua" else "Anggota"})
            return r

        rs1 = research("RS-01", "Pemantauan Mangrove Pesisir Utara Jawa", p1, ["mangrove", "pesisir"],
                       [("bayu", "Ketua"), ("sari", "Anggota"), ("dimas", "Anggota")],
                       "Pemantauan luas dan kondisi mangrove dengan citra Sentinel-2 dan data lapangan.", 4)
        rs2 = research("RS-02", "Klasifikasi Tutupan Lahan Jawa Barat", p2, ["tutupan lahan"],
                       [("rina", "Ketua"), ("maya", "Anggota")],
                       "Klasifikasi tutupan lahan multi-temporal untuk mendukung analisis kebencanaan.", 3)
        rs3 = research("RS-03", "Pemetaan Bahaya Longsor Kabupaten Bogor", p2, ["longsor", "topografi"],
                       [("hendra", "Ketua"), ("nur", "Anggota")],
                       "Pemodelan bahaya longsor memakai DEM turunan dan inventaris kejadian.", 5)
        rs4 = research("RS-04", "Deteksi Perubahan Garis Pantai", p1, ["pesisir", "abrasi"],
                       [("bayu", "Ketua"), ("koordinator", "Anggota")],
                       "Deteksi perubahan garis pantai 2000-2025 untuk kajian abrasi.", 4)

        # --- Dataset (Tabel 3.1, Gambar 3.1) ---
        def dataset(kode, judul, rs, owner, fmt, crs, wilayah, akses, topik_kw, res=None, mulai=None, selesai=None,
                    deskripsi="", tanggal=date(2025, 6, 1), meta_status="Valid"):
            a = ResearchAsset.objects.create(kode_aset=kode, judul=judul, deskripsi=deskripsi or judul, tanggal=tanggal,
                                             access_class=akses, lisensi="CC BY 4.0" if akses == "Terbuka" else "Internal PRGI",
                                             tipe_aset="Dataset", research=rs, owner=people[owner])
            bb = WILAYAH[wilayah]
            ext = {"CSV": "csv", "Shapefile": "geojson", "GeoPackage": "geojson"}.get(fmt, "txt")
            d = Dataset.objects.create(asset=a, format=fmt, sistem_koordinat=crs, cakupan_wilayah=wilayah,
                                       bbox_min_lon=bb[0], bbox_min_lat=bb[1], bbox_max_lon=bb[2], bbox_max_lat=bb[3],
                                       resolusi_spasial_m=res, periode_data_mulai=mulai, periode_data_selesai=selesai,
                                       url_penyimpanan=f"{kode}_contoh.{ext}", ukuran_file_mb=Decimal("0.01"))
            m = Metadata.objects.create(asset=a, versi_skema=1, status_validasi=meta_status,
                                        validator=users["steward"] if meta_status == "Valid" else None,
                                        tgl_validasi=dt(tanggal + timedelta(days=7)) if meta_status == "Valid" else None)
            for k, v in {"judul": judul, "abstrak": deskripsi or judul, "kata_kunci": topik_kw, "sistem_referensi": crs,
                         "cakupan_spasial": wilayah, "cakupan_temporal": f"{mulai or '?'} s.d. {selesai or '?'}",
                         "kontak": f"{people[owner].nama_lengkap} <{people[owner].email}>", "lisensi": a.lisensi}.items():
                MetadataField.objects.create(metadata=m, nama_field=k, nilai=v)
            return d

        d1 = dataset("D-001", "Citra Sentinel-2 Terkoreksi Pesisir Utara Jawa 2025", rs1, "bayu", "GeoTIFF", "EPSG:32748",
                     "Pesisir Utara Jawa", "Terbuka", "mangrove; pesisir; Sentinel-2", Decimal("10"), date(2025, 1, 1), date(2025, 12, 31),
                     "Mosaik citra Sentinel-2 Level-2A bebas awan untuk pesisir utara Jawa, terkoreksi atmosfer.", date(2025, 3, 10))
        d2 = dataset("D-002", "Peta Tutupan Lahan Jawa Barat 2024", rs2, "rina", "Shapefile", "EPSG:4326",
                     "Jawa Barat", "Terbatas", "tutupan lahan; klasifikasi", Decimal("30"), date(2024, 1, 1), date(2024, 12, 31),
                     "Peta tutupan lahan 12 kelas hasil klasifikasi citra multi-temporal tahun 2024.", date(2025, 2, 20))
        d3 = dataset("D-003", "DEM Turunan 8 m Kabupaten Bogor", rs3, "hendra", "GeoTIFF", "EPSG:32748",
                     "Kabupaten Bogor", "Terbatas", "longsor; topografi; DEM", Decimal("8"), date(2024, 1, 1), date(2024, 12, 31),
                     "Model elevasi digital resolusi 8 m hasil turunan DEMNAS untuk analisis lereng.", date(2025, 4, 2))
        d4 = dataset("D-004", "Inventaris Kejadian Longsor Jawa Barat 2015–2025", rs3, "hendra", "CSV", "EPSG:4326",
                     "Jawa Barat", "Terbuka", "longsor; inventaris", None, date(2015, 1, 1), date(2025, 12, 31),
                     "Titik kejadian longsor beserta tanggal dan sumber laporan.", date(2025, 5, 12))
        d5 = dataset("D-005", "Garis Pantai Hasil Digitasi 2000–2025", rs4, "bayu", "GeoPackage", "EPSG:32748",
                     "Pantai Utara Jawa Barat", "Terbatas", "pesisir; abrasi; garis pantai", None, date(2000, 1, 1), date(2025, 12, 31),
                     "Garis pantai tahunan hasil digitasi citra, dengan atribut tahun dan sumber citra.", date(2025, 3, 12))
        d6 = dataset("D-006", "Titik Sampel Lapangan Mangrove 2025", rs1, "sari", "CSV", "EPSG:4326",
                     "Pantai Utara Jawa Barat", "Rahasia", "mangrove; pesisir; survei lapangan", None, date(2025, 5, 1), date(2025, 8, 31),
                     "Titik plot survei mangrove beserta jenis dan kerapatan; lokasi tepat bersifat sensitif.", date(2025, 9, 15))

        # Riwayat versi metadata D-002: v1 perlu revisi, v2 valid
        m2 = d2.asset.metadata_versions.get(versi_skema=1)
        m2.status_validasi, m2.catatan_validasi = "Perlu_revisi", "Lengkapi sistem kelas tutupan lahan pada abstrak."
        m2.validator, m2.tgl_validasi = users["steward"], dt(date(2025, 2, 24))
        m2.save()
        m2b = Metadata.objects.create(asset=d2.asset, versi_skema=2, status_validasi="Valid", validator=users["steward"],
                                      tgl_validasi=dt(date(2025, 3, 3)))
        for f in m2.fields.all():
            MetadataField.objects.create(metadata=m2b, nama_field=f.nama_field,
                                         nilai=f.nilai + (" Sistem kelas mengacu SNI 7645-1:2014." if f.nama_field == "abstrak" else ""))

        # --- Provenans (Gambar 3.4 untuk D-005) ---
        for d, owner, tgl, sw in [(d1, "bayu", date(2025, 3, 10), "Google Earth Engine"), (d2, "rina", date(2025, 2, 20), "QGIS 3.34"),
                                  (d3, "hendra", date(2025, 4, 2), "SAGA GIS 9"), (d4, "hendra", date(2025, 5, 12), "Microsoft Excel"),
                                  (d6, "sari", date(2025, 9, 15), "KoboToolbox")]:
            provenance.record_event(d, users[owner], "Dibuat: dataset didaftarkan ke katalog", perangkat_lunak=sw, waktu=dt(tgl))
        for kode, tgl, kegiatan, who, src, sw in [
            ("E-101", date(2025, 3, 12), "Dibuat: digitasi garis pantai 2000–2024", "bayu", None, "QGIS 3.34"),
            ("E-117", date(2025, 7, 28), "Diubah: koreksi topologi", "dimas", None, "QGIS 3.34"),
            ("E-140", date(2026, 1, 10), "Diubah: tambah garis pantai 2025", "bayu", d1, "QGIS 3.40"),
        ]:
            e = provenance.record_event(d5, users[who], kegiatan, sumber=src.asset.kode_aset if src else "",
                                        perangkat_lunak=sw, derived_from=src, waktu=dt(tgl))
            e.kode_kejadian = kode
            e.save(update_fields=["kode_kejadian"])

        # --- Hasil karya, tautan dataset, kontribusi ---
        def output(kode, judul, rs, owner, jenis, doi, tahun, indeks, datasets, contributors):
            a = ResearchAsset.objects.create(kode_aset=kode, judul=judul, deskripsi=judul, tanggal=date(tahun, 6, 1),
                                             access_class="Terbuka", lisensi="CC BY 4.0", tipe_aset="Output",
                                             research=rs, owner=people[owner])
            o = ResearchOutput.objects.create(asset=a, jenis_output=jenis, doi_url=doi, tahun_terbit=tahun, indeks=indeks)
            for d in datasets:
                DatasetOutput.objects.create(dataset=d, output=o)
            for i, key in enumerate(contributors, 1):
                Contribution.objects.create(output=o, researcher=people[key], urutan=i)
            m = Metadata.objects.create(asset=a, versi_skema=1, standar_metadata="Dublin Core", status_validasi="Valid",
                                        validator=users["steward"], tgl_validasi=dt(date(tahun, 6, 8)))
            for k, v in {"judul": judul, "abstrak": judul, "kata_kunci": ", ".join(rs.topik_list()),
                         "sistem_referensi": "-", "cakupan_spasial": "-", "kontak": people[owner].email}.items():
                MetadataField.objects.create(metadata=m, nama_field=k, nilai=v)

        output("O-001", "Dinamika Tutupan Mangrove Pesisir Utara Jawa 2015–2025", rs1, "bayu", "Artikel jurnal",
               "https://doi.org/10.0000/contoh.2026.001", 2026, "SINTA 2", [d1, d6], ["bayu", "sari", "dimas"])
        output("O-002", "Model Kerentanan Longsor Kabupaten Bogor Berbasis DEM 8 m", rs3, "hendra", "Prosiding",
               "https://doi.org/10.0000/contoh.2026.002", 2026, "Scopus", [d3, d4], ["hendra", "nur"])

        # --- Dataset baru yang metadatanya masih Draf (contoh P11: Dataset Emisi Metana Contoh) ---
        catalog.register_dataset(users["bayu"], {
            "judul": "Dataset Emisi Metana Contoh", "deskripsi": "Estimasi fluks metana ekosistem mangrove dari pengukuran lapangan.",
            "research": rs1, "format": "CSV", "sistem_koordinat": "EPSG:4326", "cakupan_wilayah": "Pantai Utara Jawa Barat",
            "access_class": "Terbatas", "lisensi": "Internal PRGI", "kata_kunci": "mangrove; metana; emisi",
            "periode_data_mulai": date(2026, 3, 1), "periode_data_selesai": date(2026, 9, 30), "perangkat_lunak": "R 4.4",
        })

        # --- Log permintaan akses (Tabel 3.3) ---
        active, expired = today + timedelta(days=120), today - timedelta(days=5)
        for no, (tgl, pemohon, ds, tujuan, status, putus, batas, alasan) in enumerate([
            (date(2026, 9, 2), "agus", d2, "Analisis perubahan lahan di wilayah rawan longsor", "Disetujui", date(2026, 9, 4), active,
             "Tujuan sesuai dan tidak untuk publikasi ulang data mentah."),
            (date(2026, 9, 9), "maya", d6, "Validasi model klasifikasi mangrove", "Ditolak", date(2026, 9, 15), today + timedelta(days=30),
             "Lokasi titik sampel sensitif; gunakan data agregat per grid."),
            (date(2026, 9, 18), "dimas", d3, "Pemodelan longsor untuk kajian pesisir selatan", "Disetujui", date(2026, 9, 19), expired,
             "Disetujui untuk pemodelan dengan masa akses terbatas."),
            (date(2026, 10, 1), "nur", d2, "Bahan publikasi analisis bahaya", "Disetujui", date(2026, 10, 6), today + timedelta(days=60),
             "Disetujui; cantumkan sitasi dataset pada publikasi."),
            (date(2026, 10, 7), "agus", d5, "Kajian abrasi pantai utara Jawa Barat", "Diajukan", None,
             max(date(2027, 3, 31), today + timedelta(days=90)), ""),
            (date(2026, 10, 13), "maya", d6, "Validasi model (revisi): hanya kolom jenis dan kerapatan", "Disetujui", date(2026, 10, 16),
             today + timedelta(days=45), "Disetujui untuk kolom non-lokasi sesuai revisi tujuan."),
            (date(2026, 10, 20), "dimas", d2, "Pelatihan model pembelajaran mesin", "Ditolak", date(2026, 10, 23), today + timedelta(days=30),
             "Data tidak diizinkan untuk pelatihan model di luar proyek."),
        ], start=1):
            r = AccessRequest.objects.create(dataset=ds, pemohon=users[pemohon], tujuan=tujuan, status_permintaan=status,
                                             tgl_permintaan=dt(tgl), batas_waktu_akses=batas, alasan_keputusan=alasan,
                                             tgl_keputusan=dt(putus, 14) if putus else None,
                                             pemutus=UserAccount.objects.get(researcher=ds.asset.owner) if putus else None)
            if putus:
                audit.record(r.pemutus, "Putuskan akses", "ACCESS_REQUEST", r.pk, dataset=ds.asset.kode_aset,
                             keputusan=status, sumber="migrasi buku log manual")
        audit.record(users["admin"], "Migrasi data awal", "SISTEM", "seed_demo", sumber="Tugas Kelompok 4 (data ilustrasi)")

    def make_files(self):
        storage = settings.DATASET_STORAGE
        storage.mkdir(parents=True, exist_ok=True)
        for d in Dataset.objects.select_related("asset"):
            if not d.url_penyimpanan:
                d.url_penyimpanan = f"{d.asset.kode_aset}_contoh.csv"
                d.save(update_fields=["url_penyimpanan"])
            path = storage / d.url_penyimpanan
            note = f"Berkas contoh untuk {d.asset.kode_aset} {d.asset.judul}. Data ilustrasi, bukan data PRGI."
            if path.suffix == ".csv":
                text = f"# {note}\nid,lon,lat,nilai\n1,107.10,-6.05,0.42\n2,107.25,-6.10,0.57\n3,107.40,-6.12,0.61\n"
            elif path.suffix == ".geojson":
                text = ('{"type":"FeatureCollection","name":"' + d.asset.kode_aset + '","keterangan":"' + note + '",'
                        '"features":[{"type":"Feature","properties":{"id":1},"geometry":{"type":"Point","coordinates":[107.2,-6.1]}}]}\n')
            else:
                text = note + "\nFormat asli: " + d.format + "\n"
            path.write_text(text, encoding="utf-8")
