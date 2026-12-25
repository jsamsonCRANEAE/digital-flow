@echo off
setlocal
cd /d "%~dp0"
title Sienna Twin
rem Builds the van in Unreal 5.9, measures it there, writes a report, then opens the van. Can be run again at any time.
set "HERE=%~dp0"
set "OUT=Saved\Twin\SEND_TO_CLAUDE.txt"
if not exist "Import\twin.json" (echo The folder Import is missing. Right-click the zip, choose Extract All, and start this file from the new folder. & pause & exit /b 1)
if not "%HERE: =%"=="%HERE%" (echo Please move this folder to a place without spaces in its path, for example C:\SiennaTwin & pause & exit /b 1)

call :look
if defined UE goto found
echo.
echo   Unreal Engine 5.9 is not on this computer yet. Only you can install it, because Epic asks for your account and your consent to its license.
echo.
echo   1. The page of Epic Games opens now. Install the Epic Games Launcher and sign in.
echo   2. In the launcher: Unreal Engine, Library, the plus sign next to Engine Versions, choose 5.9, Install.
echo   3. Leave this window open. It goes on by itself when Unreal is there.
echo.
start "" "https://www.unrealengine.com/en-US/download"
:wait
ping -n 31 127.0.0.1 >nul
call :look
if not defined UE goto wait

:found
echo Unreal: %UE%
if not exist "Saved\Twin" mkdir "Saved\Twin"
if exist "Saved\Twin\measure.txt" del "Saved\Twin\measure.txt"
echo Building and measuring the van. The first time Unreal also prepares its shaders, and that takes longer. Leave the window alone.
"%UE%\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" "%HERE%SiennaTwin.uproject" -ExecutePythonScript="%HERE%Content\Python\twin_all.py"

rem The report: the measurements, the computer, and Unreal's own errors. Lines with a user folder in them stay out.
echo SIENNA TWIN, REPORT OF THE FIRST RUN> "%OUT%"
if exist "Saved\Twin\measure.txt" (type "Saved\Twin\measure.txt" >> "%OUT%") else (echo It stopped before measuring.>> "%OUT%")
echo.>> "%OUT%"
echo COMPUTER>> "%OUT%"
powershell -NoProfile -Command "Get-CimInstance Win32_VideoController | ForEach-Object { 'Graphics: ' + $_.Name + ', driver ' + $_.DriverVersion }; 'Memory: ' + [math]::Round((Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory / 1GB) + ' GB'; 'Processor: ' + (Get-CimInstance Win32_Processor | Select-Object -First 1).Name; 'Windows: ' + (Get-CimInstance Win32_OperatingSystem).Version" >> "%OUT%" 2>nul
echo.>> "%OUT%"
echo FROM UNREAL'S LOG>> "%OUT%"
if exist "Saved\Logs\SiennaTwin.log" powershell -NoProfile -Command "Get-Content 'Saved\Logs\SiennaTwin.log' | Where-Object { $_ -match 'Error:|Failed to compile|LogPython: Warning|Adapter has|Found D3D12 adapter|Engine Version:' -and $_ -notmatch '[\\/]Users[\\/]' } | Select-Object -First 80" >> "%OUT%" 2>nul
echo.
type "%OUT%"
clip < "%OUT%" 2>nul
echo.
echo ------------------------------------------------------------------------------
echo The report above is copied. Click into the chat with Claude and press Ctrl+V.
echo It also stands in %OUT%
echo ------------------------------------------------------------------------------
pause
if not exist "Saved\Twin\measure.txt" exit /b 1
start "" "%UE%\Engine\Binaries\Win64\UnrealEditor.exe" "%HERE%SiennaTwin.uproject" /Game/Twin/Maps/Van
exit /b 0

:look
rem Where Unreal 5.9 is: the registry, then the launcher's own list. Both are written when the installation is complete
set "UE="
for /f "tokens=2,*" %%a in ('reg query "HKLM\SOFTWARE\EpicGames\Unreal Engine\5.9" /v InstalledDirectory 2^>nul ^| find "InstalledDirectory"') do set "UE=%%b"
if defined UE if exist "%UE%\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" exit /b 0
set "UE="
set "LIST=%ProgramData%\Epic\UnrealEngineLauncher\LauncherInstalled.dat"
if exist "%LIST%" for /f "usebackq tokens=1,* delims=:" %%a in (`findstr /C:"InstallLocation" "%LIST%" ^| findstr /C:"UE_5.9"`) do set UE=%%b
if not defined UE exit /b 0
set UE=%UE:"=%
set UE=%UE:,=%
set UE=%UE:\\=\%
if "%UE:~0,1%"==" " set UE=%UE:~1%
if defined UE if exist "%UE%\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" exit /b 0
set "UE="
exit /b 0
