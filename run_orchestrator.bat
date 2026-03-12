@echo off
REM ============================================================
REM Orchestrator Agent Launcher
REM Runs the weekly literature review pipeline
REM ============================================================

REM Change to script directory
cd /d "D:\PhD\Claude\CLAUDE"

REM Log file with timestamp
for /f "tokens=2-4 delims=/ " %%a in ('date /t') do (set mydate=%%c-%%a-%%b)
for /f "tokens=1-2 delims=/:" %%a in ('time /t') do (set mytime=%%a%%b)
set logfile=orchestrator_logs\run_%mydate%_%mytime%.log

REM Run the orchestrator agent
echo.
echo ======================================================================
echo  ORCHESTRATOR AGENT - WEEKLY LITERATURE REVIEW PIPELINE
echo  Time: %date% %time%
echo ======================================================================
echo.

python orchestrator_agent.py >> %logfile% 2>&1

REM Capture exit code
set errorlevel_value=%errorlevel%

REM Display result
if %errorlevel_value% equ 0 (
    echo [SUCCESS] Orchestrator completed successfully. Log: %logfile%
    exit /b 0
) else (
    echo [ERROR] Orchestrator failed. Log: %logfile%
    exit /b 1
)
