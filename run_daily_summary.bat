@echo off
REM Daily YouTube AI News Summarizer — Launcher
REM Task Scheduler calls this file every day at 8:00 AM

REM Set your Anthropic API key here (only needed if not set system-wide)
REM set ANTHROPIC_API_KEY=your-key-here

cd /d "C:\Users\ahabibeddine\Desktop\obsidian\scripts"

python daily_summary.py >> "C:\Users\ahabibeddine\Desktop\obsidian\scripts\run.log" 2>&1
