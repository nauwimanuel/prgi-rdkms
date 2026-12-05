"""
Uji kesesuaian kode dengan aturan arsitektur Praktikum 12 (mencegah erosi arsitektur):
1. Modul Pencarian/Rekomendasi (C8, C9) dan Ringkasan (C10) hanya membaca data.
2. Hanya modul Integrasi (C12) yang boleh memanggil sistem luar lewat jaringan.
3. Perubahan data modul lain dilakukan lewat facade services.py, bukan lewat views.
"""
import ast
import re
from pathlib import Path

from django.test import SimpleTestCase

APPS = Path(__file__).resolve().parent.parent / "apps"
# Pola penulisan ORM: .save(), .delete(), .objects.create(), .filter(...).update(), dst.
WRITE_CALL = re.compile(
    r"\.(?:save|delete|bulk_create|get_or_create)\(|\.objects\.create\(|\.filter\([^\n]*\)\.update\("
)


def py_files(app):
    return [p for p in (APPS / app).rglob("*.py") if "migrations" not in p.parts and "management" not in p.parts]


class ArsitekturTest(SimpleTestCase):
    def test_modul_baca_saja_tidak_menulis_data(self):
        for app in ("discovery", "reports"):
            for path in py_files(app):
                found = WRITE_CALL.findall(path.read_text())
                self.assertEqual(found, [], f"{path.relative_to(APPS)} menulis data: {found}")

    def test_hanya_modul_integrasi_yang_memanggil_jaringan(self):
        forbidden = {"requests", "httpx", "urllib.request", "smtplib", "socket"}
        for app_dir in APPS.iterdir():
            if not app_dir.is_dir() or app_dir.name == "integrations":
                continue
            for path in py_files(app_dir.name):
                tree = ast.parse(path.read_text())
                names = {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
                names |= {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) and n.module}
                self.assertFalse(names & forbidden, f"{path.relative_to(APPS)} memanggil jaringan langsung")

    def test_views_tidak_menulis_model_modul_lain(self):
        """View hanya memanggil facade (services); penulisan data ada di services.py."""
        for path in APPS.rglob("views.py"):
            code = path.read_text()
            writes = [m for m in WRITE_CALL.findall(code)]
            allowed = path.parent.name == "identity"  # hanya menandai notifikasi milik sendiri sudah dibaca
            self.assertTrue(not writes or allowed, f"{path.relative_to(APPS)} menulis data langsung: {writes}")
