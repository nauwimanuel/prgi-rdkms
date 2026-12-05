import mimetypes
from datetime import timedelta
from pathlib import Path

from django import forms
from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied as DjangoPermissionDenied
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from apps.audit import services as audit
from apps.catalog.models import Dataset
from apps.identity.models import Role
from apps.shared.errors import BusinessRuleError, PermissionDenied

from . import services
from .models import AccessRequest


class RequestForm(forms.Form):
    jenis_akses = forms.ChoiceField(choices=AccessRequest.Jenis.choices, initial="Unduh", label="Jenis akses")
    tujuan = forms.CharField(widget=forms.Textarea(attrs={"rows": 3}), label="Tujuan penggunaan")
    batas_waktu_akses = forms.DateField(widget=forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"), label="Batas waktu akses")

    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        for f in self.fields.values():
            f.error_messages["required"] = "Kolom ini wajib diisi."
            f.widget.attrs.setdefault("class", "input")


@login_required
def new_request(request, kode):
    dataset = get_object_or_404(Dataset.objects.select_related("asset__owner__unit"), asset__kode_aset=kode)
    initial = {"batas_waktu_akses": timezone.localdate() + timedelta(days=90)}
    form = RequestForm(request.POST or None, initial=initial)
    t1_error = None
    if request.method == "POST" and form.is_valid():
        try:
            req = services.submit_request(
                request.user, dataset, form.cleaned_data["tujuan"],
                form.cleaned_data["batas_waktu_akses"], form.cleaned_data["jenis_akses"],
            )
        except BusinessRuleError as e:
            if e.field:
                form.add_error(e.field, e.message)
            else:
                t1_error = e.message
        else:
            messages.success(request, f"Permintaan {req.kode} terkirim. Pemilik data akan menerima notifikasi.")
            return redirect("access:detail", pk=req.pk)
    return render(request, "access/request_form.html", {"dataset": dataset, "form": form, "t1_error": t1_error})


@login_required
def mine(request):
    rows = AccessRequest.objects.filter(pemohon=request.user).select_related("dataset__asset__owner")
    return render(request, "access/mine.html", {"rows": rows})


@login_required
def incoming(request):
    user = request.user
    qs = AccessRequest.objects.select_related("dataset__asset__owner", "pemohon__researcher__unit")
    if not user.has_role(Role.DATA_STEWARD):
        qs = qs.filter(dataset__asset__owner_id=user.researcher_id or -1)
    status = request.GET.get("status", "Diajukan")
    if status:
        qs = qs.filter(status_permintaan=status)
    return render(request, "access/incoming.html", {"rows": qs, "status": status,
                                                    "statuses": AccessRequest.Status.values})


@login_required
def detail(request, pk):
    req = get_object_or_404(
        AccessRequest.objects.select_related("dataset__asset__owner__unit", "pemohon__researcher__unit", "pemutus"),
        pk=pk,
    )
    user = request.user
    can_decide = services.can_decide(user, req)
    if req.pemohon_id != user.pk and not can_decide:
        raise DjangoPermissionDenied("Anda tidak berhak melihat permintaan ini.")
    error = None
    if request.method == "POST" and can_decide:
        try:
            services.decide(user, req, request.POST.get("status", ""), request.POST.get("alasan", ""))
        except BusinessRuleError as e:
            error = e
            req.refresh_from_db()
        else:
            messages.success(request, f"Keputusan untuk {req.kode} disimpan dan tercatat di jejak audit.")
            return redirect("access:detail", pk=req.pk)
    allowed, reason = services.download_permission(user, req.dataset)
    return render(request, "access/detail.html", {
        "req": req, "can_decide": can_decide and req.status_permintaan == "Diajukan",
        "is_pemohon": req.pemohon_id == user.pk, "error": error,
        "can_download": allowed, "download_reason": reason,
        "history": req.dataset.access_requests.filter(pemohon=req.pemohon).exclude(pk=req.pk)[:5],
    })


@login_required
@require_POST
def cancel(request, pk):
    req = get_object_or_404(AccessRequest, pk=pk)
    try:
        services.cancel(request.user, req)
        messages.success(request, f"Permintaan {req.kode} dibatalkan.")
    except BusinessRuleError as e:
        messages.error(request, e.message)
    return redirect("access:mine")


@login_required
@require_POST
def download_link(request, kode):
    """Server memeriksa hak akses (T7) lalu menerbitkan tautan sementara 15 menit."""
    dataset = get_object_or_404(Dataset, asset__kode_aset=kode)
    try:
        token = services.issue_download_token(request.user, dataset)
    except PermissionDenied as e:
        return render(request, "access/denied.html", {"dataset": dataset, "reason": e.message}, status=403)
    return redirect("access:download", token=token)


@login_required
def download(request, token):
    try:
        dataset_id = services.verify_download_token(request.user, token)
    except PermissionDenied as e:
        return render(request, "access/denied.html", {"reason": e.message}, status=403)
    dataset = get_object_or_404(Dataset.objects.select_related("asset"), pk=dataset_id)
    # Periksa ulang saat berkas diambil, untuk berjaga-jaga jika akses berakhir sesudah tautan dibuat.
    allowed, reason = services.download_permission(request.user, dataset)
    if not allowed:
        return render(request, "access/denied.html", {"dataset": dataset, "reason": reason}, status=403)
    path = Path(settings.DATASET_STORAGE) / dataset.url_penyimpanan
    if not dataset.url_penyimpanan or not path.is_file():
        raise Http404("Berkas dataset belum tersedia di penyimpanan.")
    audit.record(request.user, "Unduh dataset", "DATASET", dataset.pk, kode=dataset.asset.kode_aset)
    ctype, _ = mimetypes.guess_type(path.name)
    return FileResponse(open(path, "rb"), as_attachment=True, filename=path.name,
                        content_type=ctype or "application/octet-stream")
