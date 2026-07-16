@echo off
REM 管理员模式启动 - 解决权限/杀毒软件拦截
chcp 65001 >nul

REM 提升为管理员权限
net session >nul 2>&1 || (
    echo [INFO] 请求管理员权限...
    powershell -Command "Start-Process -FilePath '%~f0' -Verb RunAs"
    exit /b
)

setlocal
call D:\Anaconda3\anaconda3\Scripts\activate.bat dianjiqudong
if errorlevel 1 exit /b 1

cd /d "%~dp0"
echo [INFO] 管理员模式启动
python main.py
if errorlevel 1 (
    echo.
    echo [失败] 即使管理员模式也崩溃, 请执行 fix_qt.bat
    pause
)
