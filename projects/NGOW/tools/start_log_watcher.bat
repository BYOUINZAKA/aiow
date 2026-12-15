@echo off
chcp 65001 >nul
cd /d "%~dp0..\..\.."
python "%~dp0watch_match_logs.py"
pause
