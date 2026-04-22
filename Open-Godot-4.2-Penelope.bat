@echo off
REM Opens the Godot EDITOR. Press F5 in the editor to run the game.
REM To run the game directly without the editor, use Play-Penelope.bat
set "GODOT=%~dp0tools\godot-4.2.2\Godot_v4.2.2-stable_win64.exe"
set "PROJECT=%~dp0godot"
if not exist "%GODOT%" (
  echo Godot 4.2.2 not found at:
  echo   %GODOT%
  echo Install with: winget install GodotEngine.GodotEngine --version 4.2.2
  pause
  exit /b 1
)
start "" "%GODOT%" --editor --path "%PROJECT%"
