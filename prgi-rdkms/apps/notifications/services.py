"""C13 Notifikasi: penangan peristiwa dari outbox."""
from django.urls import reverse

from apps.identity.models import Role, UserAccount

from .models import Notification


def notify(user, pesan, tautan=""):
    if user is not None:
        Notification.objects.create(user=user, pesan=pesan[:255], tautan=tautan)


def _owner_account(asset):
    return UserAccount.objects.filter(researcher_id=asset.owner_id).first()


def _stewards():
    return UserAccount.objects.filter(roles__nama_peran=Role.DATA_STEWARD)


def on_asset_registered(payload):
    from apps.catalog.models import ResearchAsset

    asset = ResearchAsset.objects.get(pk=payload["asset_id"])
    for steward in _stewards():
        notify(steward, f"Metadata {asset.kode_aset} menunggu pemeriksaan.",
               reverse("curation:review", args=[asset.kode_aset]))


def on_metadata_validated(payload):
    from apps.catalog.models import ResearchAsset

    asset = ResearchAsset.objects.get(pk=payload["asset_id"])
    status = payload["status"].replace("_", " ")
    notify(_owner_account(asset), f"Metadata {asset.kode_aset} dinyatakan {status}.",
           reverse("catalog:detail", args=[asset.kode_aset]))


def on_access_requested(payload):
    from apps.access.models import AccessRequest

    req = AccessRequest.objects.select_related("dataset__asset", "pemohon").get(pk=payload["request_id"])
    notify(_owner_account(req.dataset.asset),
           f"{req.pemohon.display_name} meminta akses ke {req.dataset.asset.kode_aset}.",
           reverse("access:detail", args=[req.pk]))


def on_access_decided(payload):
    from apps.access.models import AccessRequest

    req = AccessRequest.objects.select_related("dataset__asset").get(pk=payload["request_id"])
    notify(req.pemohon,
           f"Permintaan {req.kode} untuk {req.dataset.asset.kode_aset} {req.status_permintaan.lower()}.",
           reverse("access:detail", args=[req.pk]))
