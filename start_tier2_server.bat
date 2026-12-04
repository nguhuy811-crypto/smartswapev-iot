@echo off
chcp 65001 > nul
cd /d "%~dp0"
echo [Tier 2] Starting SmartSwapEV Backend Server on http://127.0.0.1:8000 ...
python tier2-backend-server\main.py --port 8000
pause
