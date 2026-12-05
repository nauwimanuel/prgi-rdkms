"""
Menjalankan seluruh pengujian lalu menulis ringkasan hasil ke docs/hasil_pengujian.md.
Pemakaian:  python scripts/test_report.py
"""
import datetime
import platform
import re
import subprocess
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

import django

ROOT = Path(__file__).resolve().parent.parent
out = subprocess.run([sys.executable, "manage.py", "test", "-v", "2"], cwd=ROOT, capture_output=True, text=True)
log = out.stderr + out.stdout
rows = []
for m in re.finditer(r"^(test_\w+) \(tests\.(\w+)\.(\w+)\.test_\w+\)\n?(.*?)\.\.\. (ok|FAIL|ERROR|skipped.*)$", log, re.M | re.S):
    name, module, cls, doc, status = m.groups()
    doc = doc.strip().splitlines()[-1] if doc.strip() else name.removeprefix("test_").replace("_", " ")
    rows.append((module, cls, name, doc, "Lulus" if status == "ok" else status))
summary = re.search(r"Ran (\d+) tests in ([\d.]+)s", log)
ok = "OK" in log.splitlines()[-3:] or log.rstrip().endswith("OK") or "\nOK" in log
lines = [
    "# Hasil Pengujian Otomatis PRGI-RDKMS",
    "",
    f"- Waktu eksekusi: {datetime.datetime.now(ZoneInfo('Asia/Jakarta')):%d/%m/%Y %H:%M} WIB",
    f"- Lingkungan: Python {platform.python_version()}, Django {django.get_version()}, {platform.system()}",
    f"- Jumlah uji: {summary.group(1) if summary else '?'} (durasi {summary.group(2) if summary else '?'} detik)",
    f"- Status akhir: {'SEMUA LULUS' if ok else 'ADA YANG GAGAL'}",
    "",
    "| No | Modul uji | Kelas | Uji | Deskripsi | Hasil |",
    "|---|---|---|---|---|---|",
]
for i, (module, cls, name, doc, status) in enumerate(rows, 1):
    lines.append(f"| {i} | {module} | {cls} | `{name}` | {doc} | {status} |")
lines += ["", "Log lengkap:", "", "```", log.strip()[-4000:], "```", ""]
(ROOT / "docs").mkdir(exist_ok=True)
(ROOT / "docs" / "hasil_pengujian.md").write_text("\n".join(lines), encoding="utf-8")
print("\n".join(lines[:7]))
sys.exit(0 if ok else 1)
