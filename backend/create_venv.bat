@echo off
REM Batch script to create virtual environment
cd /d "%~dp0"

if exist venv (
    echo Virtual environment already exists at venv
    exit /b 0
)

echo Searching for Python...

REM Try py launcher first (most reliable on Windows)
where py >nul 2>&1
if %ERRORLEVEL% EQU 0 (
    echo Found Python launcher (py), creating virtual environment...
    py -m venv venv
    if %ERRORLEVEL% EQU 0 (
        echo Virtual environment created successfully!
        echo.
        echo To activate it, run:
        echo   venv\Scripts\activate
        exit /b 0
    ) else (
        echo Failed to create virtual environment with py launcher
    )
)

REM Try python command
where python >nul 2>&1
if %ERRORLEVEL% EQU 0 (
    echo Found Python, creating virtual environment...
    python -m venv venv
    if %ERRORLEVEL% EQU 0 (
        echo Virtual environment created successfully!
        echo.
        echo To activate it, run:
        echo   venv\Scripts\activate
        exit /b 0
    ) else (
        echo Failed to create virtual environment with python command
    )
)

REM Try python3
where python3 >nul 2>&1
if %ERRORLEVEL% EQU 0 (
    echo Found Python3, creating virtual environment...
    python3 -m venv venv
    if %ERRORLEVEL% EQU 0 (
        echo Virtual environment created successfully!
        echo.
        echo To activate it, run:
        echo   venv\Scripts\activate
        exit /b 0
    ) else (
        echo Failed to create virtual environment with python3 command
    )
)

REM Try common installation paths
set PYTHON_PATHS=^
"%LOCALAPPDATA%\Programs\Python\Python*\python.exe" ^
"%ProgramFiles%\Python*\python.exe" ^
"%ProgramFiles(x86)%\Python*\python.exe"

for %%P in (%PYTHON_PATHS%) do (
    if exist %%P (
        echo Found Python at: %%P
        "%%P" -m venv venv
        if %ERRORLEVEL% EQU 0 (
            echo Virtual environment created successfully!
            echo.
            echo To activate it, run:
            echo   venv\Scripts\activate
            exit /b 0
        )
    )
)

echo.
echo ERROR: Python not found!
echo.
echo Please try one of the following:
echo   1. Install Python from https://www.python.org/downloads/
echo   2. Make sure Python is added to PATH
echo   3. Use the full path to python.exe
echo   4. Try running: py -m venv venv
echo.
exit /b 1

