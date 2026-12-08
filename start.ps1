# One-click start: AI service (port 8001) + web app (port 8010), then opens the browser.
# Uses the database chosen by DB_ENGINE in .env (sqlite works with no setup; mysql needs scripts\setup_mysql.ps1).
# Usage (project root):  powershell -ExecutionPolicy Bypass -File start.ps1
$ErrorActionPreference = "Stop"
$root = $PSScriptRoot
$py = & (Join-Path $root "scripts\find_python.ps1")
$port = 8010
Push-Location (Join-Path $root "backend")
try {
    Write-Host "Preparing database..." -ForegroundColor Cyan
    & $py manage.py migrate --noinput | Out-Null
    & $py manage.py seed_data
} finally { Pop-Location }
Write-Host "Starting AI service on http://127.0.0.1:8001 ..." -ForegroundColor Cyan
Start-Process -FilePath $py -ArgumentList "-m","uvicorn","ai_service.main:app","--port","8001" -WorkingDirectory $root -WindowStyle Minimized
Write-Host "Starting web app on http://127.0.0.1:$port ..." -ForegroundColor Cyan
Start-Process -FilePath $py -ArgumentList "manage.py","runserver","127.0.0.1:$port" -WorkingDirectory (Join-Path $root "backend") -WindowStyle Minimized
Start-Sleep -Seconds 8
Start-Process "http://127.0.0.1:$port"
$demo = (Get-Content (Join-Path $root ".env") | Where-Object { $_ -match '^DEMO_PASSWORD=' }) -replace '^DEMO_PASSWORD=', ''
Write-Host ""
Write-Host "App:  http://127.0.0.1:$port" -ForegroundColor Green
Write-Host "Logins: candidate@example.com / recruiter@example.com   password: $demo" -ForegroundColor Green
Write-Host "Close the two minimized Python windows to stop the servers."
