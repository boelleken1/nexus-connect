@echo off
setlocal
cd /d "%~dp0"
echo.
echo  Nexus Connect - build the installer and update files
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

where dotnet >nul 2>nul
if errorlevel 1 (
  echo Installing the .NET 8 SDK (needed to pack the installer)...
  winget install --id Microsoft.DotNet.SDK.8 -e --accept-package-agreements --accept-source-agreements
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
echo Done. The installer (NexusConnectApp-win-Setup.exe) and the update files are in: %CD%\Releases
explorer "%CD%\Releases"
pause
