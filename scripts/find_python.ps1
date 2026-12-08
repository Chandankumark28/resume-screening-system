# Returns the Python executable of the project's virtual environment (shared helper).
$root = Split-Path -Parent $PSScriptRoot
$candidates = @(
    (Join-Path $root ".venv\Scripts\python.exe"),
    (Join-Path $env:USERPROFILE ".venvs\resume-screening\Scripts\python.exe")
)
foreach ($c in $candidates) { if (Test-Path $c) { return $c } }
throw "Virtual environment not found. Create it with: py -3.12 -m venv .venv ; .\.venv\Scripts\pip install -r requirements.txt"
