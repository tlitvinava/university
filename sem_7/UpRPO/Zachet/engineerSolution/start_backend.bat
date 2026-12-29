@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo Starting backend on http://localhost:5000 ...
python back.py
pause
