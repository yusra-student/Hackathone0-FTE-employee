@echo off
REM AI Employee - Windows Task Scheduler Setup Script
REM This script creates scheduled tasks for AI Employee automation

set VAULT_PATH=%~dp0
set PYTHON_CMD=python
set SCHEDULER_SCRIPT=%VAULT_PATH%scheduler.py

echo AI Employee - Windows Task Scheduler Setup
echo ==========================================
echo.
echo Vault Path: %VAULT_PATH%
echo.

REM Check if Python is available
%PYTHON_CMD% --version >nul 2>&1
if %ERRORLEVEL% neq 0 (
    echo ERROR: Python not found in PATH
    echo Please install Python or update your PATH
    exit /b 1
)

echo Creating scheduled tasks...
echo.

REM Daily Briefing - 8:00 AM every day
echo [1/3] Creating Daily Briefing task (8:00 AM daily)...
schtasks /Create /TN "AI Employee - Daily Briefing" /TR "%PYTHON_CMD% %SCHEDULER_SCRIPT% %VAULT_PATH% --task daily-briefing" /SC DAILY /ST 08:00 /RL LIMITED /F >nul 2>&1
if %ERRORLEVEL% equ 0 (
    echo   ✓ Daily Briefing task created
) else (
    echo   ✗ Failed to create Daily Briefing task
    echo     Run as Administrator or create manually
)

REM Weekly Audit - Sunday 7:00 AM
echo [2/3] Creating Weekly Audit task (Sunday 7:00 AM)...
schtasks /Create /TN "AI Employee - Weekly Audit" /TR "%PYTHON_CMD% %SCHEDULER_SCRIPT% %VAULT_PATH% --task weekly-audit" /SC WEEKLY /D SUN /ST 07:00 /RL LIMITED /F >nul 2>&1
if %ERRORLEVEL% equ 0 (
    echo   ✓ Weekly Audit task created
) else (
    echo   ✗ Failed to create Weekly Audit task
    echo     Run as Administrator or create manually
)

REM Process Pending - Every 2 hours
echo [3/3] Creating Process Pending task (every 2 hours)...
schtasks /Create /TN "AI Employee - Process Pending" /TR "%PYTHON_CMD% %SCHEDULER_SCRIPT% %VAULT_PATH% --task process-pending" /SC HOURLY /MO 2 /RL LIMITED /F >nul 2>&1
if %ERRORLEVEL% equ 0 (
    echo   ✓ Process Pending task created
) else (
    echo   ✗ Failed to create Process Pending task
    echo     Run as Administrator or create manually
)

echo.
echo ==========================================
echo Setup Complete!
echo.
echo To view tasks:
echo   Open Task Scheduler (taskschd.msc)
echo   Look for tasks starting with "AI Employee"
echo.
echo To run tasks manually:
echo   %PYTHON_CMD% %SCHEDULER_SCRIPT% %VAULT_PATH% --task daily-briefing
echo.
echo To remove all AI Employee tasks:
echo   schtasks /Delete /TN "AI Employee - Daily Briefing" /F
echo   schtasks /Delete /TN "AI Employee - Weekly Audit" /F
echo   schtasks /Delete /TN "AI Employee - Process Pending" /F
echo.

pause
