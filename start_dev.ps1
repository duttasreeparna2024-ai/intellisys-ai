# IntelliSys AI — One-Command Windows Startup Script (Full Real-Time Mode)
Write-Host "Starting IntelliSys AI in Real-Time Mode..." -ForegroundColor Cyan

if (-Not (Test-Path ".venv")) {
    Write-Host "Creating Python virtual environment..." -ForegroundColor Yellow
    python -m venv .venv
    .\.venv\Scripts\pip.exe install -r backend\requirements.txt
}

if (-Not (Test-Path "ml\artifacts\bottleneck_bundle.joblib")) {
    Write-Host "Training offline ML models..." -ForegroundColor Yellow
    .\.venv\Scripts\python.exe ml\train_all.py
}

if (-Not (Test-Path "frontend\node_modules")) {
    Write-Host "Installing frontend dependencies..." -ForegroundColor Yellow
    Push-Location frontend
    npm install
    Pop-Location
}

if (-Not (Test-Path "frontend\dist\index.html")) {
    Write-Host "Building production React UI..." -ForegroundColor Yellow
    Push-Location frontend
    npm run build
    Pop-Location
}

Write-Host "Launching unified real-time server at http://127.0.0.1:8000 ..." -ForegroundColor Green
.\.venv\Scripts\uvicorn.exe backend.app.main:app --host 127.0.0.1 --port 8000
