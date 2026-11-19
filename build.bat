@echo off
rem Rebuilds "IO Label Maker.exe" from scratch (DECISIONS 9.4):
rem   1. recreate .venv   2. install the pinned requirements   3. run the tests   4. PyInstaller
rem Usage:  build.bat              (full build, tests need a Windows desktop session)
rem         build.bat --skip-tests
setlocal EnableExtensions
cd /d "%~dp0"

set "PY=py -3.11"
%PY% --version >/dev/null 2>&1 || set "PY=python"
%PY% --version || goto :nopython

echo [1/4] Recreating .venv ...
if exist .venv rmdir /s /q .venv
%PY% -m venv .venv || goto :fail

echo [2/4] Installing pinned requirements (requirements-dev.txt includes requirements.txt) ...
.venv\Scripts\python -m pip install --disable-pip-version-check -q -r requirements-dev.txt || goto :fail

if /i "%~1"=="--skip-tests" (
    echo [3/4] Tests skipped.
) else (
    echo [3/4] Running the tests ...
    .venv\Scripts\python -m pytest -q || goto :fail
)

echo [4/4] Building dist\IO Label Maker.exe ...
.venv\Scripts\python -m PyInstaller --noconfirm --clean label_maker.spec || goto :fail

echo.
echo Done: dist\IO Label Maker.exe
exit /b 0

:nopython
echo Python 3.11 was not found. Install it from python.org (64-bit), then run build.bat again.
exit /b 1

:fail
echo.
echo BUILD FAILED at the step above. Nothing in dist\ was replaced unless step 4 started.
exit /b 1
