@echo off
chcp 65001 >nul
cd /d "%~dp0..\..\.."

python -c "" >nul 2>&1
if not errorlevel 1 (
    python -u "%~dp0watch_match_logs.py"
    goto :end
)

py -3 -c "" >nul 2>&1
if not errorlevel 1 (
    py -3 -u "%~dp0watch_match_logs.py"
    goto :end
)

if exist "%ProgramData%\anaconda3\python.exe" (
    "%ProgramData%\anaconda3\python.exe" -u "%~dp0watch_match_logs.py"
    goto :end
)

echo [错误] 未找到可用的 Python（可能命中了 WindowsApps 空占位程序）。
:end
if errorlevel 1 echo [提示] 退出码: %errorlevel%
pause
