@echo off
setlocal
cd /d "%~dp0"
echo.
echo  Nexus Connect - build NexusConnectSetup.exe
echo  ============================================
echo.

where winget >nul 2>nul
if errorlevel 1 (
  echo winget was not found. Install "App Installer" from the Microsoft Store, then run this again.
  pause
  exit /b 1
)

set MISSING=0

where node >nul 2>nul
if errorlevel 1 (
  echo Installing Node.js...
  winget install --id OpenJS.NodeJS.LTS -e --accept-package-agreements --accept-source-agreements
  set MISSING=1
)

where python >nul 2>nul
if errorlevel 1 (
  echo Installing Python 3.12...
  winget install --id Python.Python.3.12 -e --accept-package-agreements --accept-source-agreements
  set MISSING=1
)

if not exist "%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe" if not exist "%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe" (
  echo Installing Inno Setup...
  winget install --id JRSoftware.InnoSetup -e --accept-package-agreements --accept-source-agreements
  set MISSING=1
)

if "%MISSING%"=="1" (
  echo.
  echo Some tools were just installed. Close this window and double-click BUILD-WINDOWS.bat again
  echo so Windows picks them up.
  pause
  exit /b 0
)

powershell -NoProfile -ExecutionPolicy Bypass -File "standalone\build.ps1"
if errorlevel 1 (
  echo.
  echo The build failed. Copy the last lines above and send them to me.
  pause
  exit /b 1
)

echo.
echo Done. Your installer is: %CD%\standalone\Output\NexusConnectSetup.exe
explorer "%CD%\standalone\Output"
pause
