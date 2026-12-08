# Creates the MySQL database + application user using the password in .env.
# You will be prompted for YOUR MySQL root password by the mysql client.
# Usage (from the project root):  powershell -ExecutionPolicy Bypass -File scripts\setup_mysql.ps1
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$envLine = Get-Content (Join-Path $root ".env") | Where-Object { $_ -match '^MYSQL_PASSWORD=' }
if (-not $envLine) { throw "MYSQL_PASSWORD not found in .env" }
$appPassword = $envLine.Substring("MYSQL_PASSWORD=".Length)
$mysql = (Get-Command mysql -ErrorAction SilentlyContinue).Source
if (-not $mysql) {
    $mysql = Get-ChildItem "C:\Program Files\MySQL\*\bin\mysql.exe" -ErrorAction SilentlyContinue | Select-Object -First 1 -ExpandProperty FullName
}
if (-not $mysql) { throw "mysql.exe not found. Add MySQL's bin folder to PATH." }
$sql = (Get-Content (Join-Path $root "database\setup_mysql.sql") -Raw).Replace("__APP_PASSWORD__", $appPassword)
$tmp = New-TemporaryFile
Set-Content -Path $tmp -Value $sql -Encoding ascii
try {
    Write-Host "Enter your MySQL root password when prompted..."
    Get-Content $tmp -Raw | & $mysql -u root -p
    if ($LASTEXITCODE -ne 0) { throw "mysql exited with code $LASTEXITCODE" }
    Write-Host "Database 'resume_screening' and user 'resume_app' are ready." -ForegroundColor Green
} finally {
    Remove-Item $tmp -Force
}
