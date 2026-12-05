from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from apps.access import services as access
from apps.access.models import AccessRequest
from apps.curation import services as curation
from apps.discovery import services as discovery
from apps.shared.errors import BusinessRuleError

from . import services
from .forms import AccessClassForm, DatasetForm
from .models import ResearchAsset


def _get_visible(user, kode):
    asset = discovery.visible_assets(user).filter(kode_aset=kode).first()
    if asset is None:
        raise Http404("Aset tidak ditemukan atau belum dapat Anda lihat.")
    return asset


@login_required
def detail(request, kode):
    asset = _get_visible(request.user, kode)
    meta = curation.latest(asset)
    ctx = {
        "asset": asset,
        "meta": meta,
        "meta_fields": [(curation.FIELD_LABELS.get(f.nama_field, f.nama_field), f.nilai) for f in meta.fields.all()] if meta else [],
        "rel": discovery.relationships(asset),
        "recommendations": discovery.recommend(request.user, asset),
        "can_manage": services.can_manage(request.user, asset),
        "access_form": AccessClassForm(initial={"access_class": asset.access_class}),
    }
    if asset.is_dataset:
        allowed, reason = access.download_permission(request.user, asset.dataset)
        ctx.update(
            can_download=allowed,
            download_reason=reason,
            my_requests=AccessRequest.objects.filter(dataset=asset.dataset, pemohon=request.user)[:5],
            is_owner=access.is_owner(request.user, asset.dataset),
        )
    return render(request, "catalog/detail.html", ctx)


@login_required
def mine(request):
    user = request.user
    if user.is_steward:
        assets = ResearchAsset.objects.all()
    elif user.researcher_id:
        assets = ResearchAsset.objects.filter(owner_id=user.researcher_id)
    else:
        assets = ResearchAsset.objects.none()
    rows = [(a, curation.latest(a)) for a in assets.select_related("research", "owner")]
    return render(request, "catalog/mine.html", {"rows": rows})


@login_required
def new_dataset(request):
    form = DatasetForm(request.POST or None, request.FILES or None, user=request.user)
    if request.method == "POST" and form.is_valid():
        try:
            asset = services.register_dataset(request.user, form.cleaned_data)
        except BusinessRuleError as e:
            form.add_error(e.field, e.message)
        else:
            messages.success(
                request,
                f"Dataset {asset.kode_aset} tersimpan. Metadata berstatus Draf dan menunggu pemeriksaan Data Steward.",
            )
            return redirect("catalog:detail", kode=asset.kode_aset)
    elif request.method == "POST":
        messages.error(request, "Formulir belum lengkap. Periksa kolom yang ditandai merah.")
    return render(request, "catalog/form.html", {"form": form, "required": DatasetForm.REQUIRED})


@login_required
@require_POST
def change_access(request, kode):
    asset = get_object_or_404(ResearchAsset, kode_aset=kode)
    form = AccessClassForm(request.POST)
    if form.is_valid():
        try:
            services.change_access_class(request.user, asset, form.cleaned_data["access_class"])
        except BusinessRuleError as e:
            messages.error(request, e.message)
        else:
            messages.success(request, f"Klasifikasi akses {asset.kode_aset} diubah menjadi {asset.access_class}.")
    return redirect("catalog:detail", kode=kode)
