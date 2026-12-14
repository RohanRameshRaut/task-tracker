@echo off
setlocal
REM One-click setup + dev runner (Windows). Backend :8000, frontend :5173.
cd /d "%~dp0"

call :find_python
call :find_npm
if defined PY if defined HAVE_NPM goto :setup

where winget >nul 2>nul
if errorlevel 1 goto :manual

if not defined PY (
  echo Installing Python 3.12 with winget...
  winget install -e --id Python.Python.3.12 --accept-package-agreements --accept-source-agreements
)
if not defined HAVE_NPM (
  echo Installing Node.js LTS with winget...
  winget install -e --id OpenJS.NodeJS.LTS --accept-package-agreements --accept-source-agreements
)

REM Look again, including the default install folders, so no new terminal is needed.
call :find_python
call :find_npm
if defined PY if defined HAVE_NPM goto :setup
goto :manual

:setup
echo Using Python: %PY%
if not exist backend\.venv\Scripts\python.exe (
  if exist backend\.venv rmdir /s /q backend\.venv
  %PY% -m venv backend\.venv || goto :fail
)

backend\.venv\Scripts\python.exe -m pip install -q -r backend\requirements.txt || goto :fail

if not exist frontend\node_modules (
  call npm install --prefix frontend || goto :fail
)

start "Task Tracker API" cmd /k "cd /d backend && .venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000"
start "Task Tracker UI" cmd /k "set PATH=%PATH%&& cd /d frontend && npm run dev"
timeout /t 4 >nul
start http://localhost:5173
exit /b 0

:find_python
set "PY="
py -3 -c "import sys" >nul 2>nul && set "PY=py -3"
if defined PY exit /b 0
python -c "import sys" >nul 2>nul && set "PY=python"
if defined PY exit /b 0
if not defined PY if exist "%LocalAppData%\Programs\Python\Python313\python.exe" set PY="%LocalAppData%\Programs\Python\Python313\python.exe"
if not defined PY if exist "%LocalAppData%\Programs\Python\Python312\python.exe" set PY="%LocalAppData%\Programs\Python\Python312\python.exe"
if not defined PY if exist "%LocalAppData%\Programs\Python\Python311\python.exe" set PY="%LocalAppData%\Programs\Python\Python311\python.exe"
if not defined PY if exist "%LocalAppData%\Programs\Python\Python310\python.exe" set PY="%LocalAppData%\Programs\Python\Python310\python.exe"
if not defined PY if exist "%ProgramFiles%\Python312\python.exe" set PY="%ProgramFiles%\Python312\python.exe"
if not defined PY if exist "%ProgramFiles%\Python311\python.exe" set PY="%ProgramFiles%\Python311\python.exe"
exit /b 0

:find_npm
set "HAVE_NPM="
where npm >nul 2>nul && set "HAVE_NPM=1"
if defined HAVE_NPM exit /b 0
if exist "%ProgramFiles%\nodejs\npm.cmd" (
  set "PATH=%ProgramFiles%\nodejs;%PATH%"
  set "HAVE_NPM=1"
)
exit /b 0

:manual
echo.
echo Could not find Python 3.10+ and/or Node.js 18+.
echo   Python:  https://www.python.org/downloads/  ^(tick "Add python.exe to PATH"^)
echo   Node.js: https://nodejs.org
echo Install them, open a NEW terminal, and run start.bat again.
pause
exit /b 1

:fail
echo.
echo Setup failed. Read the error above, then run start.bat again.
pause
exit /b 1