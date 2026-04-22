@echo off
REM Run the game (not the editor). Double-click this from File Explorer.
set "ROOT=%~dp0"
REM Try Godot 4.6.2 first (required for this project), fallback to 4.2.2
set "GODOT46=%USERPROFILE%\fishnetpro\Godot_v4.6.2-stable_win64.exe"
set "GODOT42=%ROOT%tools\godot-4.2.2\Godot_v4.2.2-stable_win64.exe"
set "PROJ=%ROOT%godot"
if exist "%GODOT46%" (
  set "GODOT=%GODOT46%"
) else if exist "%GODOT42%" (
  echo WARNING: Using Godot 4.2.2 but project requires 4.6.2. Some assets may not load.
  set "GODOT=%GODOT42%"
) else (
  echo Godot 4.6.2 not found. Download from https://godotengine.org/
  pause
  exit /b 1
)
REM "start" opens a separate process on your desktop.
start "" "%GODOT%" --path "%PROJ%"
