from django import template
from django.utils.html import format_html

register = template.Library()

PILL = {
    "Valid": "ok", "Disetujui": "ok", "Terbuka": "ok", "Berhasil": "ok",
    "Draf": "neutral", "Diperiksa": "info", "Diajukan": "warn", "Menunggu": "warn",
    "Perlu_revisi": "bad", "Ditolak": "bad", "Rahasia": "bad", "Kedaluwarsa": "bad",
    "Terbatas": "warn", "Dibatalkan": "neutral",
}
LABEL = {"Perlu_revisi": "Perlu revisi", "Diajukan": "Menunggu"}


@register.filter
def pill(value):
    v = str(value)
    return format_html('<span class="pill pill-{}">{}</span>', PILL.get(v, "neutral"), LABEL.get(v, v))


@register.filter
def get(d, key):
    return d.get(key) if hasattr(d, "get") else None
