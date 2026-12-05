"""
Facade modul Jejak Audit (C11) dan bus peristiwa internal.

- record(): menulis AUDIT_LOG. Dipanggil di dalam transaksi yang sama dengan
  perubahan data, sehingga perubahan dan jejaknya selalu tersimpan bersama (T6).
- emit(): menulis peristiwa ke tabel OUTBOX di transaksi yang sama.
- process_pending(): memproses outbox (peran 'Background Worker' pada P12).
  Modul lain mendaftarkan penangan (handler) lewat subscribe().
"""
import logging
from collections import defaultdict

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from .models import AuditLog, OutboxEvent

log = logging.getLogger(__name__)
_handlers = defaultdict(list)


def record(user, aksi, objek, id_objek, **detail):
    return AuditLog.objects.create(
        user=user if (user is not None and user.pk) else None,
        aksi=aksi,
        objek=objek,
        id_objek=str(id_objek),
        detail=detail,
    )


def subscribe(event_type, handler):
    if handler not in _handlers[event_type]:
        _handlers[event_type].append(handler)


def emit(event_type, **payload):
    event = OutboxEvent.objects.create(event_type=event_type, payload=payload)
    if getattr(settings, "OUTBOX_PROCESS_ON_COMMIT", False):
        transaction.on_commit(process_pending)
    return event


def process_pending(limit=200):
    """Memproses peristiwa yang belum diproses. Mengembalikan jumlah yang diproses."""
    count = 0
    pending = OutboxEvent.objects.filter(diproses_pada__isnull=True).order_by("id")[:limit]
    for event in pending:
        with transaction.atomic():
            for handler in _handlers.get(event.event_type, []):
                handler(event.payload)
            event.diproses_pada = timezone.now()
            event.save(update_fields=["diproses_pada"])
        count += 1
    return count
