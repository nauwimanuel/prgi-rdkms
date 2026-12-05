"""C12 Integrasi Eksternal: log sinkronisasi/publikasi ke sistem luar."""
from django.db import models
from django.utils import timezone


class SyncLog(models.Model):
    sistem = models.CharField(max_length=40)
    aksi = models.CharField(max_length=60)
    status = models.CharField(max_length=10)
    detail = models.TextField(blank=True)
    waktu = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = "sync_log"
        ordering = ["-waktu", "-id"]
