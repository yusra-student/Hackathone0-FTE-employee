@echo off
REM Start Playwright MCP server for browser-use skill
REM Usage: start-server.bat [port]

set PORT=%1
if "%PORT%"=="" set PORT=8808
set PID_FILE=%TEMP%\playwright-mcp-%PORT%.pid

REM Check if already running
if exist "%PID_FILE%" (
    set /p PID=<"%PID_FILE%"
    tasklist /FI "PID eq %PID%" 2>NUL | findstr /C:"%PID%" >NUL
    if %ERRORLEVEL%==0 (
        echo Playwright MCP already running on port %PORT% (PID: %PID%)
        exit /b 0
    )
)

REM Start server
echo Starting Playwright MCP server on port %PORT%...
start /B npx @playwright/mcp@latest --port %PORT% --shared-browser-context
set PID=%ERRORLEVEL%
echo %PID% > "%PID_FILE%"

timeout /t 3 /nobreak >NUL

REM Verify server started
powershell -Command "try { $response = Invoke-WebRequest -Uri 'http://localhost:%PORT%' -TimeoutSec 5 -UseBasicParsing; if ($response.StatusCode -eq 200) { Write-Host 'Playwright MCP started successfully' } else { Write-Host 'Server responded but with status: ' $response.StatusCode } } catch { Write-Host 'Server may be starting... check manually' }"

echo Playwright MCP server started (PID stored in %PID_FILE%)
echo Use stop-server.bat to stop the server
exit /b 0
