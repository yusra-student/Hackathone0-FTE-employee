@echo off
REM Stop Playwright MCP server
REM Usage: stop-server.bat [port]

set PORT=%1
if "%PORT%"=="" set PORT=8808
set PID_FILE=%TEMP%\playwright-mcp-%PORT%.pid

if exist "%PID_FILE%" (
    set /p PID=<"%PID_FILE%"
    tasklist /FI "PID eq %PID%" 2>NUL | findstr /C:"%PID%" >NUL
    if %ERRORLEVEL%==0 (
        echo Closing browser gracefully...
        python "%~dp0mcp-client.py" call -u "http://localhost:%PORT%" -t browser_close -p "{}" 2>NUL || echo Browser close skipped

        echo Stopping Playwright MCP server (PID: %PID%)...
        taskkill /PID %PID% /F 2>NUL
        timeout /t 2 /nobreak >NUL
        echo Playwright MCP stopped (was PID: %PID%)
    ) else (
        echo Playwright MCP not running (stale PID file)
    )
    del "%PID_FILE%"
) else (
    REM Try to find and kill by process name
    echo Looking for Playwright MCP processes...
    for /f "tokens=2" %%i in ('tasklist /FI "WINDOWTITLE eq *playwright*" /FO CSV /NH 2^>NUL ^| findstr /C:"node"') do (
        echo Stopping process %%i
        taskkill /PID %%i /F 2>NUL
    )
    echo Playwright MCP stop attempted
)

exit /b 0
