@echo off
setlocal
set "APP=%~dp0outputs\tri-vip\TRI-VIP-Manager.exe"
if not exist "%APP%" (
    echo Khong tim thay TRI VIP Manager tai:
    echo "%APP%"
    pause
    exit /b 1
)
start "" /D "%~dp0outputs\tri-vip" "%APP%"
if errorlevel 1 (
    echo Khong mo duoc TRI VIP Manager.
    pause
    exit /b 1
)
exit /b 0
