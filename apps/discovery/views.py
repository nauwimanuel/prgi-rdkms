from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from django.utils.dateparse import parse_date

from apps.catalog.models import AccessClass
from apps.shared.geo import WILAYAH

from . import services


@login_required
def search(request):
    g = request.GET
    params = {
        "q": g.get("q", "").strip(),
        "access_class": g.get("access_class", ""),
        "tipe": g.get("tipe", ""),
        "topik": g.get("topik", ""),
        "wilayah": g.get("wilayah", ""),
        "periode_mulai": parse_date(g.get("periode_mulai", "") or "") ,
        "periode_selesai": parse_date(g.get("periode_selesai", "") or ""),
    }
    results = services.search(request.user, **params)
    return render(request, "discovery/search.html", {
        "results": results,
        "params": g,
        "searched": any(g.get(k) for k in g),
        "access_choices": AccessClass.values,
        "topics": services.all_topics(),
        "wilayah_choices": list(WILAYAH),
    })
