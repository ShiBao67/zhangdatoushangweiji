@echo off
REM ============================================
REM  ZDT X42S 上位机 - 标准启动脚本
REM ============================================
chcp 65001 >nul
setlocal

set "CONDA_ENV=dianjiqudong"
set "CONDA_ROOT=D:\Anaconda3\anaconda3"

call "%CONDA_ROOT%\Scripts\activate.bat" %CONDA_ENV%
if errorlevel 1 (
    echo [错误] conda 激活失败, 请检查路径: %CONDA_ROOT%
    pause
    exit /b 1
)

cd /d "%~dp0"

REM 检查 PyQt5
python -c "from PyQt5 import QtCore; print('[OK] PyQt5', QtCore.PYQT_VERSION_STR, '| Qt', QtCore.QT_VERSION_STR)" 2>nul
if errorlevel 1 (
    echo [错误] PyQt5 导入失败, 请先运行 fix_qt.bat 修复
    pause
    exit /b 1
)

echo ========================================
echo   ZDT X42S 闭环步进电机上位机
echo   模式: 正常 (windows 平台)
echo ========================================
echo.

python main.py

if errorlevel 1 (
    echo.
    echo ========================================
    echo   [程序异常退出]
    echo.
    echo   常见解决方案:
    echo   1. 双击 fix_qt.bat     (重装 PyQt5)
    echo   2. 双击 run_safe.bat   (软渲染模式)
    echo   3. 双击 run_admin.bat  (管理员权限)
    echo ========================================
    pause
)
