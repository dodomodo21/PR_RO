@echo off
chcp 65001 >nul
setlocal

echo ============================================
echo   PR System Backup
echo ============================================

set "SCRIPT_DIR=%~dp0"
for %%I in ("%SCRIPT_DIR%..") do set "PROJECT_ROOT=%%~fI"
set "SOURCE=%PROJECT_ROOT%\1_Base_Data"
set "BACKUP_ROOT=%PROJECT_ROOT%\3_Archive"
set "LOG_DIR=%PROJECT_ROOT%\logs"
set "LOG_FILE=%LOG_DIR%\backup.log"
set "MAX_KEEP=30"

if not exist "%LOG_DIR%" mkdir "%LOG_DIR%"
if not exist "%BACKUP_ROOT%" mkdir "%BACKUP_ROOT%"

for /f %%I in ('powershell -NoProfile -Command "Get-Date -Format yyyy-MM-dd"') do set "DATE_TAG=%%I"
for /f %%I in ('powershell -NoProfile -Command "Get-Date -Format yyyyMMdd_HHmmss"') do set "STAMP=%%I"

set "BACKUP_DIR=%BACKUP_ROOT%\%DATE_TAG%_%STAMP%"
set "ZIP_FILE=%BACKUP_ROOT%\%DATE_TAG%_%STAMP%.zip"

echo [%DATE% %TIME%] Starting backup...>>"%LOG_FILE%"

if not exist "%SOURCE%" (
  echo Source path not found: %SOURCE%
  echo [%DATE% %TIME%] ERROR: Source path not found: %SOURCE%>>"%LOG_FILE%"
  exit /b 1
)

mkdir "%BACKUP_DIR%" >nul 2>&1
if errorlevel 1 (
  echo Failed to create backup directory.
  echo [%DATE% %TIME%] ERROR: Failed to create backup directory: %BACKUP_DIR%>>"%LOG_FILE%"
  exit /b 1
)

copy "%SOURCE%\*.csv" "%BACKUP_DIR%\" >nul
if errorlevel 1 (
  echo Failed to copy CSV files.
  echo [%DATE% %TIME%] ERROR: Failed to copy CSV files from %SOURCE%>>"%LOG_FILE%"
  rmdir /s /q "%BACKUP_DIR%" >nul 2>&1
  exit /b 1
)

powershell -NoProfile -Command "Compress-Archive -Path '%BACKUP_DIR%\*' -DestinationPath '%ZIP_FILE%' -Force"
if errorlevel 1 (
  echo Failed to create ZIP archive.
  echo [%DATE% %TIME%] ERROR: Failed to create ZIP archive: %ZIP_FILE%>>"%LOG_FILE%"
  exit /b 1
)

rmdir /s /q "%BACKUP_DIR%" >nul 2>&1

echo Backup created: %ZIP_FILE%
echo [%DATE% %TIME%] SUCCESS: Backup created: %ZIP_FILE%>>"%LOG_FILE%"

for /f "skip=%MAX_KEEP% delims=" %%F in ('dir /b /a:-d /o-d "%BACKUP_ROOT%\*.zip"') do (
  del "%BACKUP_ROOT%\%%F" >nul 2>&1
  echo [%DATE% %TIME%] INFO: Old backup deleted: %%F>>"%LOG_FILE%"
)

echo Done.
exit /b 0
