@echo off
echo ==============================================
echo       BOOTING PROJECT GAUCHO-CAL
echo Starting FastAPI Backend Services...
start "GAUCHO-BACKEND" /D "%~dp0" cmd /k "python -m uvicorn backend.main:app --reload --host 0.0.0.0 --port 8080"

echo Starting Vite React Frontend...
start "GAUCHO-FRONTEND" /D "%~dp0frontend" cmd /k "npm run dev"

echo Both services have been launched in background windows!
exit
