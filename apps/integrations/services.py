"""
C12 Integrasi Eksternal (ADR-002).

Setiap sistem luar diakses lewat satu adaptor. Pada prototipe semua adaptor
adalah adaptor tiruan (fake) yang hanya mencatat SyncLog; sistem BRIN yang
sebenarnya (SSO, kepegawaian, RIN) belum dihubungkan.
"""
from apps.curation import services as curation

from .models import SyncLog


class RepositoryPublisher:
    """Antarmuka publikasi metadata dataset Terbuka ke repositori nasional (RIN)."""

    sistem = "RIN"

    def publish(self, asset, record):  # pragma: no cover - antarmuka
        raise NotImplementedError


class FakeRINPublisher(RepositoryPublisher):
    def publish(self, asset, record):
        SyncLog.objects.create(
            sistem=self.sistem,
            aksi=f"Publikasi metadata {asset.kode_aset}",
            status="Berhasil",
            detail=str(record),
        )


publisher: RepositoryPublisher = FakeRINPublisher()


def on_access_class_changed(payload):
    """Jika dataset menjadi Terbuka dan metadatanya Valid (T4), publikasikan ke RIN."""
    from apps.catalog.models import ResearchAsset

    asset = ResearchAsset.objects.get(pk=payload["asset_id"])
    if payload.get("after") == "Terbuka" and curation.is_valid(asset):
        publisher.publish(asset, curation.export_dublin_core(curation.latest(asset)))
