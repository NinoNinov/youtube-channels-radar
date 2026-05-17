@echo off
REM Double-click this file to start the local dashboard server.
REM It opens the dashboard in your default browser at http://localhost:8765
REM Close this window to stop the server.

cd /d "%~dp0"
title YouTube Dashboard Server
python serve.py
echo.
echo Server stopped. Press any key to close this window.
pause >nul
