from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied as DjangoPermissionDenied
from django.shortcuts import get_object_or_404, redirect, render

from apps.catalog.models import ResearchAsset
from apps.shared.errors import BusinessRuleError

from . import services
from .models import Metadata


def _require_steward(user):
    if not user.is_steward:
        raise DjangoPermissionDenied("Halaman ini khusus Data Steward.")


@login_required
def queue(request):
    _require_steward(request.user)
    rows = []
    for asset in ResearchAsset.objects.select_related("owner", "research"):
        m = services.latest(asset)
        if m and m.status_validasi != Metadata.Status.VALID:
            rows.append((asset, m))
    return render(request, "curation/queue.html", {"rows": rows})


@login_required
def review(request, kode):
    _require_steward(request.user)
    asset = get_object_or_404(ResearchAsset, kode_aset=kode)
    meta = services.latest(asset)
    fields = {f.nama_field: f.nilai for f in meta.fields.all()}
    checklist = [
        (services.FIELD_LABELS[name], fields.get(name, ""), name in services.REQUIRED_FIELDS)
        for name in services.FIELD_LABELS
    ]
    error = None
    if request.method == "POST":
        try:
            services.review(request.user, meta, request.POST.get("status", ""), request.POST.get("catatan", ""))
        except BusinessRuleError as e:
            error = e
        else:
            messages.success(request, f"Status metadata {asset.kode_aset} disimpan: {meta.get_status_validasi_display()}.")
            return redirect("curation:queue")
    return render(
        request,
        "curation/review.html",
        {"asset": asset, "meta": meta, "checklist": checklist, "error": error,
         "versions": asset.metadata_versions.all()},
    )
