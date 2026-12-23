@echo off
setlocal
cd /d "%~dp0"
rem Brings the van into Unreal 5.9, measures it there, shows the result, then opens the van.
if not exist "Import\twin.json" (echo The folder Import is missing. Unpack the whole zip first. & pause & exit /b 1)
set "HERE=%~dp0"
if not "%HERE: =%"=="%HERE%" (echo Please move this folder to a place without spaces in its path, for example C:\SiennaTwin & pause & exit /b 1)
set "UE="
for /f "tokens=2,*" %%a in ('reg query "HKLM\SOFTWARE\EpicGames\Unreal Engine\5.9" /v InstalledDirectory 2^>nul ^| find "InstalledDirectory"') do set "UE=%%b"
if not defined UE set "UE=C:\Program Files\Epic Games\UE_5.9"
if not exist "%UE%\Engine\Binaries\Win64\UnrealEditor.exe" (echo Unreal Engine 5.9 was not found. Install it from the Epic Games Launcher first. & pause & exit /b 1)
if exist "Saved\Twin\measure.txt" del "Saved\Twin\measure.txt"
echo Importing and measuring. The first time Unreal also prepares its shaders. Leave the window alone.
"%UE%\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" "%HERE%SiennaTwin.uproject" -ExecutePythonScript="%HERE%Content\Python\twin_all.py"
echo.
if not exist "Saved\Twin\measure.txt" (echo It stopped before measuring. Please send the newest file from Saved\Logs. & pause & exit /b 1)
type "Saved\Twin\measure.txt"
echo.
pause
start "" "%UE%\Engine\Binaries\Win64\UnrealEditor.exe" "%HERE%SiennaTwin.uproject" /Game/Twin/Maps/Van
