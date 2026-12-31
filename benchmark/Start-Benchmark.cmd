@echo off
rem Double-click for the menu. Or directly: Start-Benchmark.cmd short NAME --ini upscaler_mode=performance
cd /d "%~dp0bench"
set PYTHONUTF8=1
python -c "import PIL" 2>nul || (
  echo Python 3.10 or newer with Pillow is needed. Install Python from https://python.org, then: python -m pip install pillow
  pause
  exit /b 1
)
set "S=%~1"
if defined S goto args
title Tequila Benchmark
echo.
echo   TEQUILA BENCHMARK
echo.
echo   1  Short    1 minute measured,  about 3 minutes in all
echo   2  Medium   3 minutes measured, about 6 minutes in all
echo   3  Long     7 minutes measured, about 11 minutes in all
echo   4  Another scene
echo.
set /p S=Your choice: 
if not defined S exit /b
if "%S%"=="1" set S=short
if "%S%"=="2" set S=medium
if "%S%"=="3" set S=long
if not "%S%"=="4" goto run
echo.
python scenes.py list
echo.
set "S="
set /p S=Name of the scene: 
if not defined S exit /b
:run
echo.
python run.py --scene %S%
echo.
pause
exit /b
:args
set "R="
for /f "tokens=1*" %%a in ("%*") do set R=%%b
python run.py %R% --scene %S%
