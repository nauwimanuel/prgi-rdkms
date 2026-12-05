"""C7 Tata Kelola Akses: ACCESS_REQUEST."""
from django.conf import settings
from django.db import models
from django.utils import timezone


class AccessRequest(models.Model):
    class Status(models.TextChoices):
        DIAJUKAN = "Diajukan", "Diajukan"
        DISETUJUI = "Disetujui", "Disetujui"
        DITOLAK = "Ditolak", "Ditolak"
        DIBATALKAN = "Dibatalkan", "Dibatalkan"

    class Jenis(models.TextChoices):
        LIHAT = "Lihat", "Lihat"
        UNDUH = "Unduh", "Unduh"

    dataset = models.ForeignKey(
        "catalog.Dataset", on_delete=models.PROTECT, related_name="access_requests"
    )
    pemohon = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="access_requests"
    )
    tujuan = models.TextField()
    jenis_akses = models.CharField(max_length=10, choices=Jenis.choices, default=Jenis.UNDUH)
    status_permintaan = models.CharField(
        max_length=12, choices=Status.choices, default=Status.DIAJUKAN
    )
    tgl_permintaan = models.DateTimeField(default=timezone.now)
    batas_waktu_akses = models.DateField()
    pemutus = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="access_decisions",
    )
    tgl_keputusan = models.DateTimeField(null=True, blank=True)
    alasan_keputusan = models.TextField(blank=True)

    class Meta:
        db_table = "access_request"
        ordering = ["-tgl_permintaan", "-id"]
        constraints = [
            # T3 juga dijaga di basis data: keputusan final wajib punya waktu dan alasan.
            models.CheckConstraint(
                condition=models.Q(status_permintaan__in=["Diajukan", "Dibatalkan"])
                | (
                    models.Q(tgl_keputusan__isnull=False)
                    & ~models.Q(alasan_keputusan="")
                ),
                name="access_decision_needs_reason",
            ),
        ]

    def __str__(self):
        return f"{self.kode} {self.dataset.asset.kode_aset} ({self.status_permintaan})"

    @property
    def kode(self):
        return f"AR-{self.pk:04d}" if self.pk else "AR-baru"

    @property
    def is_active(self):
        return (
            self.status_permintaan == self.Status.DISETUJUI
            and self.batas_waktu_akses >= timezone.localdate()
        )

    @property
    def is_expired(self):
        return (
            self.status_permintaan == self.Status.DISETUJUI
            and self.batas_waktu_akses < timezone.localdate()
        )
