"""Facade modul Metadata & Kurasi (C5)."""
from django.db import transaction
from django.utils import timezone

from apps.audit import services as audit
from apps.identity.models import Role
from apps.shared.errors import BusinessRuleError, PermissionDenied

from .models import Metadata, MetadataField

# Isian metadata minimum (mengacu ISO 19115-1 inti dan Dublin Core)
FIELD_LABELS = {
    "judul": "Judul",
    "abstrak": "Abstrak",
    "kata_kunci": "Kata kunci",
    "sistem_referensi": "Sistem referensi koordinat",
    "cakupan_spasial": "Cakupan spasial",
    "cakupan_temporal": "Cakupan temporal",
    "lineage": "Riwayat pengolahan (lineage)",
    "kontak": "Kontak pemilik",
    "lisensi": "Lisensi",
}
REQUIRED_FIELDS = ["judul", "abstrak", "kata_kunci", "sistem_referensi", "cakupan_spasial", "kontak"]


def latest(asset):
    return asset.metadata_versions.order_by("-versi_skema").first()


def is_valid(asset):
    m = latest(asset)
    return m is not None and m.status_validasi == Metadata.Status.VALID


def create_version(asset, fields, standar=Metadata.Standar.ISO_19115):
    """Membuat versi metadata baru berstatus Draf."""
    missing = [f for f in REQUIRED_FIELDS if not str(fields.get(f, "")).strip()]
    if missing:
        raise BusinessRuleError(
            "META", f"Isian metadata wajib belum diisi: {', '.join(FIELD_LABELS[f] for f in missing)}.",
            field=missing[0],
        )
    prev = latest(asset)
    m = Metadata.objects.create(
        asset=asset,
        versi_skema=(prev.versi_skema + 1) if prev else 1,
        standar_metadata=standar,
        status_validasi=Metadata.Status.DRAF,
    )
    MetadataField.objects.bulk_create(
        [MetadataField(metadata=m, nama_field=k, nilai=str(v)) for k, v in fields.items() if str(v).strip()]
    )
    return m


def review(user, metadata, status, catatan=""):
    """Data Steward menetapkan status kurasi (Diperiksa, Valid, Perlu_revisi)."""
    if not user.has_role(Role.DATA_STEWARD):
        raise PermissionDenied("Hanya Data Steward yang dapat memvalidasi metadata.")
    if status not in (Metadata.Status.DIPERIKSA, Metadata.Status.VALID, Metadata.Status.PERLU_REVISI):
        raise BusinessRuleError("META", "Status kurasi tidak dikenal.", field="status")
    if status == Metadata.Status.PERLU_REVISI and not catatan.strip():
        raise BusinessRuleError(
            "META", "Tuliskan catatan revisi agar pemilik tahu apa yang perlu diperbaiki.", field="catatan"
        )
    if metadata != latest(metadata.asset):
        raise BusinessRuleError("META", "Hanya versi metadata terbaru yang dapat dikurasi.")
    with transaction.atomic():
        before = metadata.status_validasi
        metadata.status_validasi = status
        metadata.validator = user
        metadata.tgl_validasi = timezone.now()
        metadata.catatan_validasi = catatan
        metadata.save()
        audit.record(
            user, "Validasi metadata", "METADATA", metadata.pk,
            aset=metadata.asset.kode_aset, sebelum=before, sesudah=status, catatan=catatan,
        )
        audit.emit(
            "MetadataValidated", asset_id=metadata.asset_id, metadata_id=metadata.pk, status=status
        )
    return metadata


def export_dublin_core(metadata):
    """Ekspor sederhana ke elemen Dublin Core (dasar interoperabilitas, P12)."""
    d = metadata.as_dict()
    asset = metadata.asset
    return {
        "dc:identifier": asset.kode_aset,
        "dc:title": d.get("judul", asset.judul),
        "dc:description": d.get("abstrak", asset.deskripsi),
        "dc:subject": d.get("kata_kunci", ""),
        "dc:creator": asset.owner.nama_lengkap,
        "dc:date": asset.tanggal.isoformat(),
        "dc:type": asset.tipe_aset,
        "dc:format": getattr(getattr(asset, "dataset", None), "format", ""),
        "dc:coverage": d.get("cakupan_spasial", ""),
        "dc:rights": d.get("lisensi", asset.lisensi),
    }
