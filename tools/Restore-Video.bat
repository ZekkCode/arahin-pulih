@echo off
setlocal
rem ==== Drag-and-drop file video ke file ini untuk restorasi + pewarnaan ====
rem Bisa juga dari terminal:  Restore-Video.bat "C:\path\video.mp4" --denoise strong
cd /d "%~dp0"
if "%~1"=="" (
  echo Seret ^(drag^) file video ke ikon Restore-Video.bat, atau:
  echo   Restore-Video.bat "video.mp4" [opsi]
  echo.
  python restore_video.py -h
  pause
  exit /b
)
if not exist "%USERPROFILE%\.video-restore\models\ddcolor.onnx" (
  echo Model belum ada, menjalankan setup sekali saja...
  python restore_video.py --setup || (pause & exit /b 1)
)
python restore_video.py %*
echo.
pause
