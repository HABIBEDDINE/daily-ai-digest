@echo off
REM Daily YouTube AI News Summarizer — Launcher
cd /d "C:\Users\ahabibeddine\Desktop\obsidian\scripts"
set PYTHONIOENCODING=utf-8
set PYTHONUTF8=1
"C:\Python314\python.exe" -X utf8 daily_summary.py >> "C:\Users\ahabibeddine\Desktop\obsidian\scripts\run.log" 2>&1
