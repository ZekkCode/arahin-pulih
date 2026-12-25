@echo off
rem Untuk saat kamu sedang memakai laptop: 2 thread, prioritas sangat rendah (lebih lambat, tidak mengganggu).
if "%~1"=="" ( echo Seret file video ke ikon ini. & pause & exit /b 1 )
call "%~dp0_python.bat" jalankan "%~1" --diam
pause
