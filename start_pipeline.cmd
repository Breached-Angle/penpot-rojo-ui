@echo off
setlocal
cd /d "%~dp0"
where rojo >nul 2>&1 || (echo Install Rojo and add it to PATH first. & pause & exit /b 1)
set "PYTHON_CMD=python"
python --version >nul 2>&1 || set "PYTHON_CMD=py -3"
%PYTHON_CMD% --version >nul 2>&1 || set "PYTHON_CMD=uv run --no-project --offline python"
%PYTHON_CMD% --version || (echo Install Python 3.9 or newer. & pause & exit /b 1)
start "Penpot server" cmd /k %PYTHON_CMD% serve_plugin.py
start "UI watcher" cmd /k %PYTHON_CMD% converter/convert.py --watch
rojo serve
pause
