@echo off
rem Install onnxruntime + opencv + numpy dan download model DDColor (~980 MB). Cukup sekali.
cd /d "%~dp0"
python restore_video.py --setup
pause
