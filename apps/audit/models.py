"""
C11 Jejak Audit: AUDIT_LOG yang hanya bisa ditambah (append-only),
dan tabel OUTBOX untuk peristiwa internal (pola transactional outbox, ADR-001).
"""
from django.conf import settings
from django.db import models
from django.utils import timezone


class AppendOnlyError(Exception):
    """Dilempar ketika ada upaya mengubah atau menghapus catatan audit."""


class AppendOnlyQuerySet(models.QuerySet):
    def update(self, **kwargs):
        raise AppendOnlyError("Catatan audit tidak boleh diubah.")

    def delete(self):
        raise AppendOnlyError("Catatan audit tidak boleh dihapus.")


class AuditLog(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, on_delete=models.PROTECT, related_name="audit_logs"
    )
    aksi = models.CharField(max_length=60)
    objek = models.CharField(max_length=40)
    id_objek = models.CharField(max_length=40)
    waktu = models.DateTimeField(default=timezone.now)
    detail = models.JSONField(default=dict, blank=True)

    objects = AppendOnlyQuerySet.as_manager()

    class Meta:
        db_table = "audit_log"
        ordering = ["-waktu", "-id"]

    def save(self, *args, **kwargs):
        if self.pk is not None:
            raise AppendOnlyError("Catatan audit tidak boleh diubah.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise AppendOnlyError("Catatan audit tidak boleh dihapus.")

    def __str__(self):
        return f"{self.waktu:%Y-%m-%d %H:%M} {self.aksi} {self.objek}#{self.id_objek}"


class OutboxEvent(models.Model):
    event_type = models.CharField(max_length=40)
    payload = models.JSONField(default=dict)
    dibuat_pada = models.DateTimeField(default=timezone.now)
    diproses_pada = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "outbox_event"
        ordering = ["id"]

    def __str__(self):
        return f"{self.event_type} #{self.pk}"
