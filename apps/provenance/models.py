"""C6 Provenans: PROVENANCE_EVENT, termasuk relasi unary 'diturunkan dari'."""
from django.conf import settings
from django.db import models
from django.utils import timezone


class ProvenanceEvent(models.Model):
    dataset = models.ForeignKey(
        "catalog.Dataset", on_delete=models.CASCADE, related_name="provenance_events"
    )
    kode_kejadian = models.CharField(max_length=20, blank=True)
    kegiatan = models.CharField(max_length=200)
    pelaku = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="provenance_events"
    )
    waktu = models.DateTimeField(default=timezone.now)
    sumber = models.CharField(max_length=200, blank=True)
    perangkat_lunak = models.CharField(max_length=60, blank=True)
    derived_from = models.ForeignKey(
        "catalog.Dataset",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="derived_events",
    )

    class Meta:
        db_table = "provenance_event"
        ordering = ["waktu", "id"]

    def __str__(self):
        return f"{self.kode_kejadian or self.pk} {self.kegiatan}"
