@echo off
cd /d "%~dp0"
uv run --frozen python -X utf8 run.py --shape round --strategy D --damped --shield --menu --record
if errorlevel 1 pause
