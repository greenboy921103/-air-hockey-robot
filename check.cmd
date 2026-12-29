@echo off
cd /d "%~dp0"
uv run --frozen python -m pytest -q
if errorlevel 1 pause
