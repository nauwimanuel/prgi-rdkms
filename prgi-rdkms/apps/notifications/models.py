"""C13 Notifikasi (di dalam aplikasi; email dicatat sebagai rencana integrasi)."""
from django.conf import settings
from django.db import models
from django.utils import timezone


class Notification(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notifications"
    )
    pesan = models.CharField(max_length=255)
    tautan = models.CharField(max_length=200, blank=True)
    dibaca = models.BooleanField(default=False)
    dibuat_pada = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = "notification"
        ordering = ["-dibuat_pada", "-id"]
