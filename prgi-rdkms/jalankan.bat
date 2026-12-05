@echo off
REM ============================================================
REM  PRGI-RDKMS - jalankan prototipe di Windows (klik dua kali)
REM ============================================================
cd /d "%~dp0"
where py >nul 2>nul && (set PY=py -3) || (set PY=python)
if not exist .venv (
  echo [1/4] Membuat lingkungan Python...
  %PY% -m venv .venv || goto :nopython
)
call .venv\Scripts\activate.bat
echo [2/4] Memasang paket (hanya lama di awal)...
python -m pip install -q -r requirements.txt || goto :error
echo [3/4] Menyiapkan basis data...
python manage.py migrate -v 0 || goto :error
python manage.py seed_demo || goto :error
echo [4/4] Aplikasi berjalan di http://127.0.0.1:8000  (tutup jendela ini untuk berhenti)
start "" http://127.0.0.1:8000
python manage.py runserver 127.0.0.1:8000
goto :eof
:nopython
echo Python belum terpasang. Pasang dari https://www.python.org/downloads/ dan centang "Add python.exe to PATH".
pause
goto :eof
:error
echo Terjadi kesalahan. Salin pesan di atas lalu tanyakan ke anggota kelompok.
pause
