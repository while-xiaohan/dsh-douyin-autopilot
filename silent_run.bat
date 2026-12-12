@echo off
chcp 65001 >nul
set PYTHONUTF8=1
set PYTHONIOENCODING=utf-8
cd /d "%~dp0"
"E:\Python\python.exe" main.py %* >> logs\cron.out 2>&1
