@echo off
setlocal

set "SCRIPT_PATH=C:\Users\ipad\Desktop\PR_RO\4_Scripts\Start_PR_RO.bat"
set "SHORTCUT_PATH=%USERPROFILE%\Desktop\PR_RO.lnk"
set "ICON_PATH=%SystemRoot%\System32\shell32.dll,167"
set "VBS_FILE=%TEMP%\create_pr_system_shortcut.vbs"

if not exist "%SCRIPT_PATH%" (
    echo [ERROR] Start script was not found:
    echo %SCRIPT_PATH%
    pause
    exit /b 1
)

(
echo Set oWS = WScript.CreateObject^("WScript.Shell"^)
echo sLinkFile = "%SHORTCUT_PATH%"
echo Set oLink = oWS.CreateShortcut^(sLinkFile^)
echo oLink.TargetPath = "%SCRIPT_PATH%"
echo oLink.WorkingDirectory = "C:\Users\ipad\Desktop\PR_RO"
echo oLink.Description = "Start PR_RO"
echo oLink.IconLocation = "%ICON_PATH%"
echo oLink.WindowStyle = 1
echo oLink.Save
) > "%VBS_FILE%"

cscript //nologo "%VBS_FILE%"
del "%VBS_FILE%" >nul 2>&1

echo Desktop shortcut created:
echo %SHORTCUT_PATH%
echo.
pause
exit /b 0
