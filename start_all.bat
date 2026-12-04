@echo off
chcp 65001 > nul
cd /d "%~dp0"
echo Dang khoi dong 3 tang doc lap cho He thong SmartSwapEV IoT...
start "Tang 2 - Backend Server (8000)" cmd /k "call start_tier2_server.bat"
timeout /t 2 /nobreak > nul
start "Tang 1 - Hardware Simulator (8081)" cmd /k "call start_tier1_hardware.bat"
start "Tang 3 - Client App (3000)" cmd /k "call start_tier3_app.bat"
timeout /t 2 /nobreak > nul
start "" "http://127.0.0.1:3000"
start "" "http://127.0.0.1:8081"
echo.
echo Da mo 3 tien trinh doc lap:
echo   - Tang 3 (Ung dung Web/Mobile App): http://127.0.0.1:3000
echo   - Tang 1 (Ban Mo phong Phan cung)  : http://127.0.0.1:8081
echo   - Tang 2 (Backend API Docs)       : http://127.0.0.1:8000/api/docs
echo.
pause
