@echo off
REM Double-click to kill any leftover dashboard server on port 8765.
REM Useful if start_dashboard.bat fails with "Only one usage of each socket address".

setlocal
set FOUND=0
for /f "tokens=5" %%a in ('netstat -ano ^| findstr :8765 ^| findstr LISTENING') do (
    echo Killing dashboard server PID %%a
    taskkill /F /PID %%a >nul 2>&1
    set FOUND=1
)
if %FOUND%==0 (
    echo No dashboard server was running on port 8765.
) else (
    echo Dashboard server stopped.
)
echo.
pause
