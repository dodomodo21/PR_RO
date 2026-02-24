@echo off
setlocal

set "PROJECT_ROOT=C:\Users\ipad\Desktop\PR_RO"
set "PORT=8080"
set "URL=http://127.0.0.1:%PORT%/index.html"

echo ============================================
echo               Start PR_RO
echo ============================================
echo.

where python >nul 2>&1
if %ERRORLEVEL% EQU 0 (
    set "PY_CMD=python"
) else (
    where py >nul 2>&1
    if %ERRORLEVEL% EQU 0 (
        set "PY_CMD=py -3"
    ) else (
        echo [ERROR] Python was not found in PATH.
        echo Install Python and try again.
        echo.
        pause
        exit /b 1
    )
)

echo [1/2] Starting local server on port %PORT% ...
start "PR_RO Server" cmd /k "cd /d "%PROJECT_ROOT%" && %PY_CMD% -m http.server %PORT%"

timeout /t 2 /nobreak >nul

echo [2/2] Opening browser ...
start "" "%URL%"

echo.
echo PR_RO started.
echo To stop server: close window "PR_RO Server" or press Ctrl+C in it.
echo.
exit /b 0
