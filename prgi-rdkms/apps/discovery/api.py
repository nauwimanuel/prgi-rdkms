"""REST API pencarian dan detail aset (dipakai Aplikasi Web; P12 Container)."""
from django.http import Http404
from django.utils.dateparse import parse_date
from rest_framework.decorators import api_view
from rest_framework.response import Response

from apps.curation import services as curation

from . import services


def _asset_json(a):
    d = getattr(a, "dataset", None) if a.is_dataset else None
    return {
        "kode": a.kode_aset, "judul": a.judul, "tipe": a.tipe_aset, "access_class": a.access_class,
        "pemilik": a.owner.nama_lengkap, "penelitian": a.research.kode_penelitian,
        "format": d.format if d else None,
        "resolusi_spasial_m": float(d.resolusi_spasial_m) if d and d.resolusi_spasial_m else None,
        "cakupan_wilayah": d.cakupan_wilayah if d else None,
    }


@api_view(["GET"])
def asset_list(request):
    g = request.query_params
    qs = services.search(
        request.user, q=g.get("q", ""), access_class=g.get("access_class", ""), tipe=g.get("tipe", ""),
        topik=g.get("topik", ""), wilayah=g.get("wilayah", ""),
        periode_mulai=parse_date(g.get("periode_mulai", "") or ""),
        periode_selesai=parse_date(g.get("periode_selesai", "") or ""),
    )
    return Response({"jumlah": qs.count(), "hasil": [_asset_json(a) for a in qs]})


@api_view(["GET"])
def asset_detail(request, kode):
    a = services.visible_assets(request.user).filter(kode_aset=kode).first()
    if a is None:
        raise Http404
    meta = curation.latest(a)
    data = _asset_json(a)
    data["metadata"] = {"versi": meta.versi_skema, "status": meta.status_validasi,
                        "dublin_core": curation.export_dublin_core(meta)} if meta else None
    data["rekomendasi"] = [{"kode": o.kode_aset, "alasan": r} for o, r in services.recommend(request.user, a)]
    return Response(data)
