# After scripts\setup_mysql.ps1 succeeded: migrate MySQL, seed demo data and run the Django tests on MySQL.
# Usage (project root):  powershell -ExecutionPolicy Bypass -File scripts\verify_mysql.ps1
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$py = & (Join-Path $PSScriptRoot "find_python.ps1")
Push-Location (Join-Path $root "backend")
try {
    $env:DB_ENGINE = "mysql"
    & $py manage.py migrate --noinput;        if ($LASTEXITCODE) { throw "migrate failed" }
    & $py manage.py seed_data;                if ($LASTEXITCODE) { throw "seed_data failed" }
    & $py manage.py test tests --noinput;     if ($LASTEXITCODE) { throw "tests failed" }
    Write-Host "MySQL migrations, seed data and Django tests all succeeded." -ForegroundColor Green
    Write-Host "To use MySQL by default, set DB_ENGINE=mysql in .env" -ForegroundColor Green
} finally { Pop-Location }
