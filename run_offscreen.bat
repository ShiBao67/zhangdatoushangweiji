@echo off
REM offscreen 模式启动 - 不创建真实窗口
chcp 65001 >nul
setlocal

call D:\Anaconda3\anaconda3\Scripts\activate.bat dianjiqudong
if errorlevel 1 exit /b 1

set QT_QPA_PLATFORM=offscreen

cd /d "%~dp0"
echo [INFO] offscreen 模式启动 (无窗口, 程序逻辑可运行)
python main.py
if errorlevel 1 (
    echo.
    echo [失败] offscreen 也崩溃, 请执行 fix_qt.bat 修复
    pause
)
