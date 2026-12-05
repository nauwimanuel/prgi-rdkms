"""Menu samping per peran (struktur navigasi Praktikum 11)."""
from django.urls import reverse

from .models import Role


def navigation(request):
    user = request.user
    if not user.is_authenticated:
        return {}
    R = Role
    items = [
        ("Beranda", "reports:beranda", None),
        ("Jelajah Aset", "discovery:search", None),
        ("Kelola Aset", "catalog:mine", (R.PENELITI, R.DATA_STEWARD)),
        ("Kurasi Metadata", "curation:queue", (R.DATA_STEWARD,)),
        ("Permintaan Saya", "access:mine", (R.PENELITI,)),
        ("Permintaan Masuk", "access:incoming", (R.PENELITI, R.DATA_STEWARD)),
        ("Ringkasan Riset", "reports:summary", (R.KOORDINATOR, R.PIMPINAN, R.DATA_STEWARD, R.ADMINISTRATOR)),
        ("Audit Aktivitas", "audit:list", (R.ADMINISTRATOR, R.DATA_STEWARD)),
        ("Administrasi", "identity:users", (R.ADMINISTRATOR,)),
    ]
    path = request.path
    menu = []
    for label, name, roles in items:
        if roles and not user.has_role(*roles):
            continue
        url = reverse(name)
        active = path == url if url == "/" else path.startswith(url)
        menu.append({"label": label, "url": url, "active": active})
    unread = user.notifications.filter(dibaca=False).count()
    return {"menu": menu, "unread_notifications": unread, "user_roles": sorted(user.role_names())}
