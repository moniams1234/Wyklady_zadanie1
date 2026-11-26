@echo off
chcp 65001 >nul
cd /d "%~dp0"
set PYTHONIOENCODING=utf-8
python odswiez.py >> "dane\odswiez.log" 2>&1
