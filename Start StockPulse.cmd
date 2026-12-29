@echo off
cd /d "%~dp0"
if not exist frontend\dist\index.html (
  pushd frontend
  call npm.cmd ci || exit /b 1
  call npm.cmd run build || exit /b 1
  popd
)
cd backend
if exist "..\..\..\work\venv\Scripts\python.exe" (
  "..\..\..\work\venv\Scripts\python.exe" local.py
) else (
  uv run --python 3.12 --with-requirements requirements.txt local.py
)
pause
