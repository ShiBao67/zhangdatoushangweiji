@echo off
REM 软渲染模式启动 - 绕过显卡驱动问题
chcp 65001 >nul
setlocal

call D:\Anaconda3\anaconda3\Scripts\activate.bat dianjiqudong
if errorlevel 1 exit /b 1

set QT_OPENGL=software
set QT_QUICK_BACKEND=software
set QT_ENABLE_HIGHDPI_SCALING=1

cd /d "%~dp0"
echo [INFO] 软件渲染模式启动 (绕过显卡驱动)
python main.py
if errorlevel 1 (
    echo.
    echo [失败] 软渲染也崩溃, 请执行 fix_qt.bat 修复
    pause
)
