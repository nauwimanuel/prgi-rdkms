@echo off
REM Menjalankan seluruh pengujian otomatis (U-01..U-08, aturan T1-T7, arsitektur)
cd /d "%~dp0"
if not exist .venv (echo Jalankan jalankan.bat sekali dulu. & pause & goto :eof)
call .venv\Scripts\activate.bat
python manage.py test -v 2
pause
