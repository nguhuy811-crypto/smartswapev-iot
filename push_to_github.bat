@echo off
chcp 65001 > nul
cd /d "%~dp0"
echo ==========================================================
echo   Dang SmartSwapEV IoT len GitHub
echo ==========================================================
where git >nul 2>nul
if errorlevel 1 goto nogit

echo.
echo B1: Vao https://github.com/new -> tao repo RONG (khong tick README/.gitignore), vi du: smartswapev-iot
echo B2: Copy URL repo (dang https://github.com/TEN-BAN/smartswapev-iot.git)
echo.
set /p REPO=Dan URL repo vao day roi Enter: 
if "%REPO%"=="" goto norepo

if not exist .git git init -b main
git add .
git commit -m "SmartSwapEV IoT - He thong tu doi pin xe may dien (3 tang)"
git branch -M main
git remote remove origin >nul 2>nul
git remote add origin %REPO%
git push -u origin main
echo.
echo Xong! (Neu duoc hoi dang nhap, dang nhap tai khoan GitHub cua ban.)
pause
exit /b 0

:nogit
echo Chua cai Git. Tai tai https://git-scm.com/download/win , cai xong chay lai file nay.
pause
exit /b 1

:norepo
echo Ban chua dan URL repo.
pause
exit /b 1
