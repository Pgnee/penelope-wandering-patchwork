@echo off
REM Re-import textures/resources after changing PNGs.
REM After GPU + rembg: python tools/postprocess_prop_cutouts.py
REM Headless import — no editor window.
set "ROOT=%~dp0"
set "GODOT=%ROOT%tools\godot-4.2.2\Godot_v4.2.2-stable_win64.exe"
set "PROJ=%ROOT%godot"
if not exist "%GODOT%" (
  echo Godot 4.2.2 not found at:
  echo   %GODOT%
  echo Copy Godot 4.2.2 win64 here, or: winget install GodotEngine.GodotEngine --version 4.2.2
  pause
  exit /b 1
)
"%GODOT%" --path "%PROJ%" --headless --import
echo Import finished.
pause
