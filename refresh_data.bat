@echo off
REM Silent refresh: re-fetches RSS feeds and rebuilds the dashboard HTML.
REM No browser opens, no server starts. Use this for scheduled refreshes.
REM Logs go to refresh.log in the project folder.

cd /d "%~dp0"

echo. >> refresh.log
echo === Refresh started %DATE% %TIME% === >> refresh.log
python refresh_activity.py >> refresh.log 2>&1
if errorlevel 1 (
    echo Refresh activity FAILED. >> refresh.log
    exit /b 1
)
python build_dashboard.py >> refresh.log 2>&1
echo === Refresh finished %DATE% %TIME% === >> refresh.log
