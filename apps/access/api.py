"""REST API tata kelola akses (alur utama B)."""
from django.shortcuts import get_object_or_404
from django.urls import reverse
from django.utils.dateparse import parse_date
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response

from apps.catalog.models import Dataset
from apps.shared.api import error_response
from apps.shared.errors import BusinessRuleError

from . import services
from .models import AccessRequest


def _req_json(r):
    return {"id": r.pk, "kode": r.kode, "dataset": r.dataset.asset.kode_aset, "status": r.status_permintaan,
            "batas_waktu_akses": r.batas_waktu_akses, "alasan_keputusan": r.alasan_keputusan or None}


@api_view(["POST"])
def create_request(request):
    d = request.data
    dataset = get_object_or_404(Dataset, asset__kode_aset=d.get("dataset", ""))
    try:
        r = services.submit_request(request.user, dataset, d.get("tujuan", ""),
                                    parse_date(str(d.get("batas_waktu_akses", ""))),
                                    d.get("jenis_akses", "Unduh"))
    except BusinessRuleError as e:
        return error_response(e)
    return Response(_req_json(r), status=status.HTTP_201_CREATED)


@api_view(["POST"])
def decide_request(request, pk):
    r = get_object_or_404(AccessRequest, pk=pk)
    try:
        services.decide(request.user, r, request.data.get("status", ""), request.data.get("alasan", ""))
    except BusinessRuleError as e:
        return error_response(e)
    return Response(_req_json(r))


@api_view(["POST"])
def download_link(request, kode):
    dataset = get_object_or_404(Dataset, asset__kode_aset=kode)
    try:
        token = services.issue_download_token(request.user, dataset)
    except BusinessRuleError as e:
        return error_response(e)
    return Response({"url": request.build_absolute_uri(reverse("access:download", args=[token])),
                     "berlaku_detik": 900})
