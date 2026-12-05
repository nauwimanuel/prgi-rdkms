"""C10 Ringkasan & Laporan (hanya membaca data modul lain)."""
from collections import OrderedDict

from django.db.models import Count

from apps.access.models import AccessRequest
from apps.catalog.models import AccessClass, ResearchAsset
from apps.curation.models import Metadata
from apps.registry.models import Project, Research, Researcher


def dashboard_counts():
    latest_status = {}
    for m in Metadata.objects.order_by("asset_id", "-versi_skema"):
        latest_status.setdefault(m.asset_id, m.status_validasi)
    return {
        "aset": ResearchAsset.objects.count(),
        "dataset": ResearchAsset.objects.filter(tipe_aset="Dataset").count(),
        "output": ResearchAsset.objects.filter(tipe_aset="Output").count(),
        "proyek": Project.objects.count(),
        "penelitian": Research.objects.count(),
        "peneliti": Researcher.objects.count(),
        "per_akses": {
            c: ResearchAsset.objects.filter(access_class=c).count() for c in AccessClass.values
        },
        "meta_valid": sum(1 for s in latest_status.values() if s == "Valid"),
        "meta_menunggu": sum(1 for s in latest_status.values() if s in ("Draf", "Diperiksa")),
        "permintaan_menunggu": AccessRequest.objects.filter(status_permintaan="Diajukan").count(),
    }


def access_recap(start, end):
    """Laporan 'Rekap Permintaan Akses Dataset' (Tugas 4, Gambar 3.3)."""
    rows = OrderedDict()
    qs = (
        AccessRequest.objects.filter(tgl_permintaan__date__gte=start, tgl_permintaan__date__lte=end)
        .select_related("dataset__asset")
        .order_by("dataset__asset__kode_aset", "tgl_permintaan")
    )
    for r in qs:
        a = r.dataset.asset
        row = rows.setdefault(
            a.kode_aset,
            {"kode": a.kode_aset, "judul": a.judul, "diajukan": 0, "disetujui": 0, "ditolak": 0,
             "menunggu": 0, "dibatalkan": 0, "_hari": []},
        )
        row["diajukan"] += 1
        key = {"Disetujui": "disetujui", "Ditolak": "ditolak", "Diajukan": "menunggu",
               "Dibatalkan": "dibatalkan"}[r.status_permintaan]
        row[key] += 1
        if r.tgl_keputusan:
            row["_hari"].append((r.tgl_keputusan.date() - r.tgl_permintaan.date()).days)
    total = {"diajukan": 0, "disetujui": 0, "ditolak": 0, "menunggu": 0, "dibatalkan": 0, "_hari": []}
    for row in rows.values():
        row["rata_hari"] = round(sum(row["_hari"]) / len(row["_hari"]), 1) if row["_hari"] else None
        for k in ("diajukan", "disetujui", "ditolak", "menunggu", "dibatalkan"):
            total[k] += row[k]
        total["_hari"] += row["_hari"]
    total["rata_hari"] = round(sum(total["_hari"]) / len(total["_hari"]), 1) if total["_hari"] else None
    return list(rows.values()), total


def assets_per_unit():
    return (
        ResearchAsset.objects.values("owner__unit__nama_unit")
        .annotate(jumlah=Count("id"))
        .order_by("-jumlah")
    )
