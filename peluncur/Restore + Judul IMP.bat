@echo off
rem Seret video ke file ini: restorasi standar + judul "Indonesia Masa Lampau" / "fb @IndonesiaPASt".
if "%~1"=="" ( echo Seret file video ke ikon ini. & pause & exit /b 1 )
call "%~dp0_python.bat" jalankan "%~1" --branding imp
pause
