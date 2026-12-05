#!/usr/bin/env bash
# PRGI-RDKMS - jalankan prototipe di macOS/Linux:  bash jalankan.sh
set -e
cd "$(dirname "$0")"
[ -d .venv ] || python3 -m venv .venv
source .venv/bin/activate
echo "[1/3] Memasang paket..."; python -m pip install -q -r requirements.txt
echo "[2/3] Menyiapkan basis data..."; python manage.py migrate -v 0; python manage.py seed_demo
echo "[3/3] Buka http://127.0.0.1:8000  (Ctrl+C untuk berhenti)"
python manage.py runserver 127.0.0.1:8000
