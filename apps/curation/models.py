"""C5 Metadata & Kurasi: METADATA dan entitas lemah METADATA_FIELD."""
from django.conf import settings
from django.db import models


class Metadata(models.Model):
    class Status(models.TextChoices):
        DRAF = "Draf", "Draf"
        DIPERIKSA = "Diperiksa", "Diperiksa"
        VALID = "Valid", "Valid"
        PERLU_REVISI = "Perlu_revisi", "Perlu revisi"

    class Standar(models.TextChoices):
        DUBLIN_CORE = "Dublin Core", "Dublin Core"
        ISO_19115 = "ISO 19115", "ISO 19115"

    asset = models.ForeignKey(
        "catalog.ResearchAsset", on_delete=models.CASCADE, related_name="metadata_versions"
    )
    versi_skema = models.PositiveSmallIntegerField(default=1)
    standar_metadata = models.CharField(
        max_length=20, choices=Standar.choices, default=Standar.ISO_19115
    )
    status_validasi = models.CharField(max_length=15, choices=Status.choices, default=Status.DRAF)
    validator = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="validated_metadata",
    )
    tgl_validasi = models.DateTimeField(null=True, blank=True)
    catatan_validasi = models.TextField(blank=True)
    dibuat_pada = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "metadata"
        ordering = ["asset", "-versi_skema"]
        constraints = [
            models.UniqueConstraint(fields=["asset", "versi_skema"], name="uniq_metadata_versi")
        ]

    def __str__(self):
        return f"Metadata {self.asset.kode_aset} v{self.versi_skema} ({self.status_validasi})"

    def as_dict(self):
        return {f.nama_field: f.nilai for f in self.fields.all()}


class MetadataField(models.Model):
    """Entitas lemah: identifier = metadata_id + nama_field."""

    metadata = models.ForeignKey(Metadata, on_delete=models.CASCADE, related_name="fields")
    nama_field = models.CharField(max_length=60)
    nilai = models.TextField()

    class Meta:
        db_table = "metadata_field"
        constraints = [
            models.UniqueConstraint(fields=["metadata", "nama_field"], name="uniq_metadata_field")
        ]
