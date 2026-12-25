@echo off
rem Sekali saja: buat .venv proyek dan pasang dependensi.
cd /d "%~dp0.."
if not exist ".venv\Scripts\python.exe" ( python -m venv .venv || ( echo Python 3.11+ belum terpasang. & pause & exit /b 1 ) )
".venv\Scripts\python.exe" -m pip install --upgrade pip
".venv\Scripts\python.exe" -m pip install -r requirements.txt
where ffmpeg >nul 2>nul || echo PERHATIAN: ffmpeg belum ada. Pasang dengan: winget install Gyan.FFmpeg
call "%~dp0_python.bat" cek
pause
