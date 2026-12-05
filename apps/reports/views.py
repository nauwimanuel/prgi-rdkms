from datetime import date

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import render
from django.utils import timezone
from django.utils.dateparse import parse_date

from apps.access.models import AccessRequest
from apps.curation import services as curation
from apps.identity.models import Role
from apps.catalog.models import ResearchAsset

from . import services


@login_required
def beranda(request):
    user = request.user
    tasks = []
    if user.is_steward:
        n = sum(1 for a in ResearchAsset.objects.all()
                if (m := curation.latest(a)) and m.status_validasi in ("Draf", "Diperiksa"))
        tasks.append(("Metadata menunggu pemeriksaan", n, "curation:queue"))
    if user.researcher_id:
        n = AccessRequest.objects.filter(dataset__asset__owner_id=user.researcher_id,
                                         status_permintaan="Diajukan").count()
        tasks.append(("Permintaan akses masuk", n, "access:incoming"))
        n = AccessRequest.objects.filter(pemohon=user, status_permintaan="Diajukan").count()
        tasks.append(("Permintaan saya menunggu keputusan", n, "access:mine"))
    recent = ResearchAsset.objects.select_related("owner").order_by("-dibuat_pada", "-id")[:5]
    return render(request, "reports/beranda.html", {
        "tasks": tasks,
        "counts": services.dashboard_counts(),
        "recent": recent,
        "notifications": user.notifications.all()[:6],
    })


@login_required
def summary(request):
    if not request.user.has_role(Role.KOORDINATOR, Role.PIMPINAN, Role.DATA_STEWARD, Role.ADMINISTRATOR):
        raise PermissionDenied("Ringkasan riset untuk koordinator, pimpinan, dan pengelola.")
    today = timezone.localdate()
    first = AccessRequest.objects.order_by("tgl_permintaan").values_list("tgl_permintaan", flat=True).first()
    default_start = timezone.localtime(first).date().replace(day=1) if first else date(today.year, 1, 1)
    start = parse_date(request.GET.get("mulai", "") or "") or default_start
    end = parse_date(request.GET.get("selesai", "") or "") or today
    rows, total = services.access_recap(start, end)
    return render(request, "reports/summary.html", {
        "counts": services.dashboard_counts(), "rows": rows, "total": total,
        "start": start, "end": end, "per_unit": services.assets_per_unit(), "today": today,
    })
