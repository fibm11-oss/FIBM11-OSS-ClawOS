@echo off
chcp 65001 >nul
echo ==========================================
echo   ClawOS Autonomous Agent System
echo   Version: 1.0.0
echo ==========================================
echo.

set CLAW_HOME=%~dp0..
cd /d "%CLAW_HOME%"

if not exist .\memory mkdir .\memory
if not exist .\logs mkdir .\logs

echo [ClawOS] Starting autonomous agent...
python main.py %*

if errorlevel 1 (
    echo [ClawOS] Failed to start. Check memory/claw.log for details.
    pause
)
