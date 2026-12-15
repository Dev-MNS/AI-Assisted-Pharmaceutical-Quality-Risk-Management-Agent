@echo off
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (python Engage.pyz) else (py -3 Engage.pyz)
pause
