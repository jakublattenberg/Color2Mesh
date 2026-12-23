@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo First run Spustit_Color2Mesh.cmd and close the app.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -m pip install -r requirements.txt pyinstaller==6.22.3
if errorlevel 1 goto error
".venv\Scripts\python.exe" -m PyInstaller --noconfirm --clean --onedir --name Color2Mesh --icon "%CD%\web\color2mesh-logo.jpeg" --add-data "%CD%\index.html;." --add-data "%CD%\web;web" --collect-all shapely "%CD%\app.py"
if errorlevel 1 goto error
echo Built dist\Color2Mesh\Color2Mesh.exe
echo Keep the entire dist\Color2Mesh folder together.
pause
exit /b 0
:error
echo Build failed. See above.
pause
exit /b 1
