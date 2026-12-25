param([string]$Python311 = "$env:LOCALAPPDATA\Programs\Python\Python311\python.exe")
$ErrorActionPreference='Stop'
Push-Location -LiteralPath $PSScriptRoot
try {
    $python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
    if (-not (Test-Path -LiteralPath $python)) {
        if (Test-Path -LiteralPath $Python311) { & $Python311 -m venv .venv }
        else { & py.exe -3.11 -m venv .venv }
        if ($LASTEXITCODE -ne 0) { throw 'Python 3.11 is required.' }
    }
    & $python -c "import sys; assert sys.version_info[:2]==(3,11)"
    if ($LASTEXITCODE -ne 0) { throw 'Wrong Python version' }
    & $python -m pip install -r requirements.txt --extra-index-url https://download.pytorch.org/whl/cu128
    if ($LASTEXITCODE -ne 0) { throw 'Python dependencies failed' }
    & $python -m pip check
    if ($LASTEXITCODE -ne 0) { throw 'Python compatibility check failed' }
    Set-Location -LiteralPath website
    & npm.cmd ci --no-audit --no-fund
    if ($LASTEXITCODE -ne 0) {throw 'NPM dependencies failed'}
    & npm.cmd run build
    if ($LASTEXITCODE -ne 0) {throw 'Build failed'}
}
finally {Pop-Location}
