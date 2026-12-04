@echo off
chcp 65001 > nul
cd /d "%~dp0"
echo [Tier 1] Starting SmartSwapEV Hardware Simulator on http://127.0.0.1:8081 ...
python tier1-hardware-sim\simulator_main.py --port 8081 --backend-url http://127.0.0.1:8000
pause
