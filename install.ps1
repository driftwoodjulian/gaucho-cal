Write-Host "=============================" -ForegroundColor Cyan
Write-Host "  Gaucho-Cal Setup Utility" -ForegroundColor Cyan
Write-Host "=============================" -ForegroundColor Cyan
Write-Host ""

Write-Host "[1/4] Verifying Python installation..." -ForegroundColor Yellow
if (-not (Get-Command "python" -ErrorAction SilentlyContinue)) {
    Write-Host "ERROR: Python is not installed or not inside your environment PATH. Please install Python 3.9+ from python.org." -ForegroundColor Red
    pause
    exit 1
}
Write-Host "  -> Python OK" -ForegroundColor Green

Write-Host "[2/4] Verifying Node.js installation..." -ForegroundColor Yellow
if (-not (Get-Command "npm" -ErrorAction SilentlyContinue)) {
    Write-Host "ERROR: NPM is not installed or not inside your environment PATH. Please install Node.js from nodejs.org." -ForegroundColor Red
    pause
    exit 1
}
Write-Host "  -> Node.js OK" -ForegroundColor Green

Write-Host "`n[3/4] Installing Python Backend Dependencies..." -ForegroundColor Cyan
python -m pip install -r backend/requirements.txt
if ($LASTEXITCODE -ne 0) {
    Write-Host "Warning: Pip encountered an issue installing requirements." -ForegroundColor Red
}

Write-Host "`n[4/4] Installing Frontend Dependencies..." -ForegroundColor Cyan
Push-Location "frontend"
npm install
if ($LASTEXITCODE -ne 0) {
    Write-Host "Warning: Npm encountered an issue installing requirements." -ForegroundColor Red
}
Pop-Location

Write-Host "`n========================================================" -ForegroundColor Magenta
Write-Host " Initialization Complete!" -ForegroundColor Magenta
Write-Host " A fresh SQLite database will be generated automatically " -ForegroundColor Yellow
Write-Host " the first time the server starts." -ForegroundColor Yellow
Write-Host "========================================================" -ForegroundColor Magenta
Write-Host "`nYou can launch the application by running: start_gaucho.bat" -ForegroundColor Cyan
Write-Host ""
pause
