@echo off
setlocal

REM Assume project root is this BAT location
cd /d "%~dp0"

echo [TruthLens] Using backend/.venv as backend virtualenv...
if not exist "backend\.venv\" (
  echo [TruthLens] backend\.venv not found, creating virtualenv and installing dependencies (first run may take a while)...
  pushd backend
  python -m venv .venv
  if errorlevel 1 (
    echo [TruthLens] Failed to create virtualenv. Please ensure Python 3.11+ is installed and on PATH.
    pause
    exit /b 1
  )
  call .venv\Scripts\python -m pip install --upgrade pip
  call .venv\Scripts\python -m pip install -r requirements.txt
  if errorlevel 1 (
    echo [TruthLens] Failed to install backend dependencies. Please check network and requirements.txt.
    pause
    exit /b 1
  )
  popd
) else (
  echo [TruthLens] Detected backend\.venv, skipping creation and install.
)

echo.
echo [TruthLens] Starting backend API at http://127.0.0.1:8089 ...
echo (Window stays open on error: cmd /k. Close manually when done.)
start "TruthLens backend" cmd /k "cd /d \"%~dp0backend\" && call .venv\Scripts\python -m uvicorn app.main:app --host 127.0.0.1 --port 8089"

echo.
echo [TruthLens] Starting frontend dev server at http://127.0.0.1:5173 ...
if not exist "frontend\node_modules\" (
  echo [TruthLens] frontend\node_modules not found, running npm install (first run may take a while)...
  pushd frontend
  call npm install
  popd
)
start "TruthLens frontend" cmd /k "cd /d \"%~dp0frontend\" && npm run dev"

echo.
echo [TruthLens] Backend and frontend have been started (in separate windows):
echo   - Backend API docs: http://127.0.0.1:8089/docs
echo   - Backend health:   http://127.0.0.1:8089/health
echo   - Frontend home:   http://127.0.0.1:5173/
echo   - Workflow page:   http://127.0.0.1:5173/workflow
echo.
echo Waiting a few seconds then probing http://127.0.0.1:8089/health ...
timeout /t 4 /nobreak >nul
powershell -NoProfile -Command "try { $r=Invoke-WebRequest -UseBasicParsing http://127.0.0.1:8089/health -TimeoutSec 5; Write-Host '[TruthLens] health OK:' $r.StatusCode } catch { Write-Host '[TruthLens] health check failed (backend may still be starting or port blocked):' $_.Exception.Message }"
echo.
echo Press any key to close this launcher window (backend and frontend will keep running in their own terminals).
pause >nul

endlocal
exit /b 0

