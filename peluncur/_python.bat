@echo off
rem Menjalankan Restore Studio memakai Python di .venv proyek.
set "RS_ROOT=%~dp0.."
set "PYTHONPATH=%RS_ROOT%\src"
"%RS_ROOT%\.venv\Scripts\python.exe" -m restore_studio %*
