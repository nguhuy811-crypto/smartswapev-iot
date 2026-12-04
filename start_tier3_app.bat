@echo off
chcp 65001 > nul
cd /d "%~dp0"
echo [Tier 3] Starting SmartSwapEV Client App on http://127.0.0.1:3000 ...
python tier3-client-app\app_main.py --port 3000 --backend-url http://127.0.0.1:8000
pause
