@echo off
chcp 65001 > nul

REM SpaceRadar Launcher
REM Double-click this file to run SpaceRadar

echo ================================================
echo    SpaceRadar - Disk Space Radar
echo ================================================
echo.

REM Get the directory where this bat file is located
set SCRIPT_DIR=%~dp0

REM Check if Python is available
python --version > nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python not found! Please install Python first.
    echo Download: https://www.python.org/downloads/
    pause
    exit /b 1
)

REM Change to the script directory
cd /d "%SCRIPT_DIR%"

REM Check if space-radar is installed
python -c "import space_radar" > nul 2>&1
if errorlevel 1 (
    echo [Setup] First time run, installing SpaceRadar...
    echo.
    python -m pip install -e "%SCRIPT_DIR%" -q
    if errorlevel 1 (
        echo [ERROR] Installation failed!
        pause
        exit /b 1
    )
    echo [OK] Installation complete!
    echo.
)

REM Run SpaceRadar interactive menu
echo Starting SpaceRadar...
echo.
python -m space_radar.cli

echo.
echo ================================================
echo  SpaceRadar finished.
echo ================================================
echo.
pause
