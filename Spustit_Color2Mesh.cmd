@echo off
setlocal
cd /d "%~dp0"
title Color2Mesh
if exist ".venv\Scripts\python.exe" goto run
echo Installing Color2Mesh for the first time...
where py >nul 2>nul
if errorlevel 1 goto python
py -3 -m venv .venv
if errorlevel 1 goto error
goto deps
:python
where python >nul 2>nul
if errorlevel 1 goto missing
python -m venv .venv
if errorlevel 1 goto error
:deps
".venv\Scripts\python.exe" -m pip install --upgrade pip
if errorlevel 1 goto error
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto error
:run
".venv\Scripts\python.exe" -c "import numpy, scipy, PIL, shapely; from shapely import constrained_delaunay_triangles; assert int(PIL.__version__.split('.')[0]) >= 13" >nul 2>nul
if errorlevel 1 goto deps
".venv\Scripts\python.exe" app.py
if errorlevel 1 goto error
goto end
:missing
echo Python was not found. Install 64-bit Python 3.14 and enable PATH.
goto error
:error
echo.
echo Color2Mesh could not start. See the messages above.
pause
exit /b 1
:end
endlocal
