@echo off
setlocal
rem ==== Drag-and-drop video ke sini: restorasi + warna + HD + judul "Indonesia Masa Lampau" ====
cd /d "%~dp0"
if "%~1"=="" (
  echo Seret ^(drag^) file video ke ikon file ini.
  pause
  exit /b
)
if not exist "%USERPROFILE%\.video-restore\models\ddcolor.onnx" (
  echo Model belum ada, menjalankan setup sekali saja...
  python restore_video.py --setup || (pause & exit /b 1)
)
python restore_video.py %* --title "Indonesia Masa Lampau" --credit "fb @IndonesiaPASt"
echo.
pause
