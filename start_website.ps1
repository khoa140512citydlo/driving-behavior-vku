param([ValidateRange(1,65535)][int]$Port = 8772)
$ErrorActionPreference = 'Stop'
$python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $python)) {
  $python = (Get-Command python.exe -ErrorAction Stop).Source
}
& $python -I (Join-Path $PSScriptRoot 'website\serve.py') --port $Port
exit $LASTEXITCODE
