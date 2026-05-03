@echo off
setlocal EnableDelayedExpansion

echo ================================================
echo    SpaceRadar - Disk Space Radar
echo ================================================
echo.

REM Check if space-radar is installed
python -c "import space_radar" 2>nul
if errorlevel 1 (
    echo [Setup] First run, installing SpaceRadar...
    echo.
    python -m pip install -e "%~dp0" -q
    echo [Done] Installation complete!
    echo.
)

REM Launch interactive menu
python -m space_radar.cli

echo.
echo Press any key to exit...
pause >nul
