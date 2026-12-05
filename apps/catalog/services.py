"""
Facade modul Katalog Aset Riset (C4).
Alur utama A (P12): pendaftaran aset -> metadata Draf -> kurasi -> dapat ditemukan.
"""
import re

from django.db import transaction
from django.utils import timezone

from apps.audit import services as audit
from apps.curation import services as curation
from apps.identity.models import Role
from apps.provenance import services as provenance
from apps.shared.errors import BusinessRuleError, PermissionDenied
from apps.shared.geo import WILAYAH

from .models import AccessClass, Dataset, ResearchAsset


def next_code(prefix="D"):
    numbers = [
        int(m.group(1))
        for code in ResearchAsset.objects.filter(kode_aset__startswith=f"{prefix}-").values_list(
            "kode_aset", flat=True
        )
        if (m := re.match(rf"{prefix}-(\d+)$", code))
    ]
    return f"{prefix}-{(max(numbers) + 1) if numbers else 1:03d}"


def can_manage(user, asset):
    """Pemilik aset dan Data Steward boleh mengelola aset."""
    return user.has_role(Role.DATA_STEWARD) or (
        user.researcher_id is not None and asset.owner_id == user.researcher_id
    )


def register_dataset(user, data):
    """Mendaftarkan dataset baru beserta metadata versi 1 (Draf).

    `data` berisi: judul, deskripsi, research, format, sistem_koordinat,
    cakupan_wilayah, resolusi_spasial_m, periode_data_mulai, periode_data_selesai,
    access_class, lisensi, kata_kunci, lineage, perangkat_lunak.
    """
    if user.researcher_id is None:
        raise PermissionDenied("Hanya akun peneliti yang dapat mendaftarkan dataset.")
    if data.get("access_class") == AccessClass.TERBUKA:
        # T4: dataset hanya boleh Terbuka jika metadata terbaru sudah Valid.
        raise BusinessRuleError(
            "T4",
            "Dataset baru belum bisa diklasifikasikan Terbuka karena metadatanya masih Draf. "
            "Pilih Terbatas atau Rahasia, lalu ubah ke Terbuka setelah metadata dinyatakan Valid.",
            field="access_class",
        )
    mulai, selesai = data.get("periode_data_mulai"), data.get("periode_data_selesai")
    if mulai and selesai and selesai < mulai:
        raise BusinessRuleError(
            "DOMAIN", "Tanggal akhir periode data tidak boleh lebih awal dari tanggal mulai.",
            field="periode_data_selesai",
        )
    bbox = WILAYAH.get(data.get("cakupan_wilayah"), (None, None, None, None))

    with transaction.atomic():
        asset = ResearchAsset.objects.create(
            kode_aset=next_code("D"),
            judul=data["judul"],
            deskripsi=data.get("deskripsi", ""),
            tanggal=timezone.localdate(),
            access_class=data["access_class"],
            lisensi=data.get("lisensi", ""),
            tipe_aset=ResearchAsset.Tipe.DATASET,
            research=data["research"],
            owner=user.researcher,
        )
        dataset = Dataset.objects.create(
            asset=asset,
            format=data["format"],
            sistem_koordinat=data.get("sistem_koordinat", ""),
            cakupan_wilayah=data.get("cakupan_wilayah", ""),
            bbox_min_lon=bbox[0], bbox_min_lat=bbox[1], bbox_max_lon=bbox[2], bbox_max_lat=bbox[3],
            resolusi_spasial_m=data.get("resolusi_spasial_m"),
            periode_data_mulai=mulai,
            periode_data_selesai=selesai,
        )
        berkas = data.get("berkas")
        if berkas:
            _store_file(dataset, berkas)
        temporal = f"{mulai or '?'} s.d. {selesai or '?'}" if (mulai or selesai) else ""
        curation.create_version(
            asset,
            {
                "judul": data["judul"],
                "abstrak": data.get("deskripsi", ""),
                "kata_kunci": data.get("kata_kunci", ""),
                "sistem_referensi": data.get("sistem_koordinat", ""),
                "cakupan_spasial": data.get("cakupan_wilayah", ""),
                "cakupan_temporal": temporal,
                "lineage": data.get("lineage", ""),
                "kontak": f"{user.researcher.nama_lengkap} <{user.researcher.email}>",
                "lisensi": data.get("lisensi", ""),
            },
        )
        provenance.record_event(  # T5
            dataset, user, "Dibuat: dataset didaftarkan ke katalog",
            perangkat_lunak=data.get("perangkat_lunak", ""),
            derived_from=data.get("derived_from"),
        )
        audit.record(user, "Daftar aset", "RESEARCH_ASSET", asset.pk, kode=asset.kode_aset)
        audit.emit("AssetRegistered", asset_id=asset.pk, owner_id=asset.owner_id)
    return asset


def _store_file(dataset, berkas):
    """Menyimpan berkas unggahan ke penyimpanan berkas (pengganti object storage)."""
    from pathlib import Path

    from django.conf import settings

    storage = Path(settings.DATASET_STORAGE)
    storage.mkdir(parents=True, exist_ok=True)
    safe = re.sub(r"[^A-Za-z0-9._-]", "_", Path(berkas.name).name)[-80:]
    name = f"{dataset.asset.kode_aset}_{safe}"
    with open(storage / name, "wb") as fh:
        for chunk in berkas.chunks():
            fh.write(chunk)
    dataset.url_penyimpanan = name
    dataset.ukuran_file_mb = round(berkas.size / (1024 * 1024), 2)
    dataset.save(update_fields=["url_penyimpanan", "ukuran_file_mb"])


def update_dataset(user, asset, changes, kegiatan="Diubah: metadata deskriptif diperbarui"):
    """Mengubah atribut dataset; setiap perubahan dicatat sebagai provenans (T5)."""
    if not can_manage(user, asset):
        raise PermissionDenied("Anda bukan pemilik aset ini.")
    with transaction.atomic():
        before = {}
        for field, value in changes.items():
            target = asset if hasattr(asset, field) and field in {"judul", "deskripsi", "lisensi"} else asset.dataset
            before[field] = str(getattr(target, field))
            setattr(target, field, value)
        asset.save()
        asset.dataset.save()
        provenance.record_event(asset.dataset, user, kegiatan)
        audit.record(
            user, "Ubah aset", "RESEARCH_ASSET", asset.pk,
            sebelum=before, sesudah={k: str(v) for k, v in changes.items()},
        )
        audit.emit("DatasetChanged", asset_id=asset.pk)
    return asset


def change_access_class(user, asset, new_class):
    """Mengubah klasifikasi akses. T4: menjadi Terbuka hanya jika metadata terbaru Valid."""
    if not can_manage(user, asset):
        raise PermissionDenied("Hanya pemilik data atau Data Steward yang dapat mengubah klasifikasi akses.")
    if new_class not in AccessClass.values:
        raise BusinessRuleError("DOMAIN", "Klasifikasi akses tidak dikenal.", field="access_class")
    if new_class == AccessClass.TERBUKA and not curation.is_valid(asset):
        raise BusinessRuleError(
            "T4",
            "Dataset belum bisa dibuka untuk umum: metadata terbarunya belum berstatus Valid. "
            "Minta Data Steward memeriksa metadata terlebih dahulu.",
            field="access_class",
        )
    with transaction.atomic():
        before = asset.access_class
        asset.access_class = new_class
        asset.save(update_fields=["access_class"])
        if asset.is_dataset:
            provenance.record_event(asset.dataset, user, f"Diubah: klasifikasi akses {before} -> {new_class}")
        audit.record(
            user, "Ubah klasifikasi akses", "RESEARCH_ASSET", asset.pk, sebelum=before, sesudah=new_class
        )
        audit.emit("AccessClassChanged", asset_id=asset.pk, before=before, after=new_class)
    return asset
