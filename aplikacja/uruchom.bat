@echo off
rem Uruchamia aplikację z widocznym oknem konsoli (do diagnozy). Na co dzień używaj skrótu na pulpicie,
rem który uruchamia ją bez okna przez pythonw.exe.
chcp 65001 >nul
cd /d "%~dp0"
set PYTHONIOENCODING=utf-8
echo Uruchamiam aplikacje Asseco Poland...
python serwer.py
if errorlevel 1 pause
