@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo First run Spustit_Color2Mesh.cmd and close the app.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -m pip install pyinstaller
if errorlevel 1 goto error
".venv\Scripts\python.exe" -m PyInstaller --noconfirm --clean --onedir --name Color2Mesh --add-data "index.html;." --add-data "web;web" --collect-all shapely app.py
if errorlevel 1 goto error
echo Built dist\Color2Mesh\Color2Mesh.exe
echo Keep the entire dist\Color2Mesh folder together.
pause
exit /b 0
:error
echo Build failed. See above.
pause
exit /b 1
