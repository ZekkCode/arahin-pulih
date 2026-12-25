@echo off
rem Seret video ke file ini: restorasi standar (denoise + warna + HD), tanpa judul.
rem Menjalankan lagi video yang sama = melanjutkan pekerjaan yang terhenti.
if "%~1"=="" ( echo Seret file video ke ikon ini. & pause & exit /b 1 )
call "%~dp0_python.bat" jalankan "%~1"
pause
