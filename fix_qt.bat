@echo off
REM ============================================
REM  ZDT X42S 上位机 - Qt 环境修复脚本
REM ============================================
chcp 65001 >nul
setlocal EnableDelayedExpansion

echo.
echo ============================================
echo   Qt 平台插件加载失败 - 一键修复
echo ============================================
echo.
echo   本脚本会尝试以下方案：
echo   1. 重新安装 PyQt5 5.15.10（覆盖损坏的 DLL）
echo   2. 重新安装 PyQt5-Qt5 5.15.2（Qt 运行时）
echo   3. 重新安装 PyQt5-sip
echo   4. 验证修复结果
echo.
echo   注意：pip install 需要联网，耗时 1-3 分钟
echo.
pause

REM 激活 conda 环境
call D:\Anaconda3\anaconda3\Scripts\activate.bat dianjiqudong
if errorlevel 1 (
    echo [错误] conda 激活失败
    pause
    exit /b 1
)

echo.
echo [步骤 1/4] 卸载现有 PyQt5...
pip uninstall PyQt5 PyQt5-Qt5 PyQt5-sip -y
if errorlevel 1 (
    echo [警告] 卸载过程有警告，继续...
)

echo.
echo [步骤 2/4] 清理可能的旧版冲突包...
pip uninstall PyQt5-sip PyQtWebEngine PyQtWebEngine-Qt5 PyQtChart PyQtChart-Qt5 PyQtDataVisualization -y 2>nul

echo.
echo [步骤 3/4] 重新安装 PyQt5 5.15.10（PyPI 官方源）...
pip install --upgrade --force-reinstall --no-cache-dir PyQt5==5.15.10 PyQt5-Qt5==5.15.2 PyQt5-sip==12.13.0
if errorlevel 1 (
    echo.
    echo [错误] 安装失败！请检查网络
    echo 可能的解决方案：
    echo   - 切换国内源: pip install -i https://pypi.tuna.tsinghua.edu.cn/simple PyQt5==5.15.10
    pause
    exit /b 1
)

echo.
echo [步骤 4/4] 验证 PyQt5 是否可用...
python -c "import PyQt5; from PyQt5 import QtCore; print('[OK] PyQt5 导入成功:', QtCore.PYQT_VERSION_STR, '| Qt', QtCore.QT_VERSION_STR)"
if errorlevel 1 (
    echo [失败] PyQt5 仍然无法导入
    pause
    exit /b 1
)

echo.
echo ============================================
echo   [完成] 修复完成！现在可以尝试运行：
echo.
echo     python main.py
echo.
echo   如果仍然崩溃，请尝试：
echo     run_safe.bat        (使用 offscreen 平台)
echo     run_admin.bat       (管理员模式启动)
echo ============================================
pause
