from django.contrib.auth.decorators import login_required
from django.http import Http404
from django.shortcuts import render

from apps.discovery import services as discovery

from . import services


@login_required
def history(request, kode):
    """Laporan 'Riwayat Asal-usul Dataset' (Tugas 4, Gambar 3.4)."""
    asset = discovery.visible_assets(request.user).filter(kode_aset=kode, tipe_aset="Dataset").first()
    if asset is None:
        raise Http404("Dataset tidak ditemukan.")
    ds = asset.dataset
    return render(request, "provenance/history.html", {
        "asset": asset,
        "events": services.history(ds),
        "sources": services.sources(ds),
        "derivatives": services.derivatives(ds),
    })
