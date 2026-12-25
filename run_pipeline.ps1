param(
    [switch]$Smoke, [switch]$Resume,
    [ValidatePattern('^[A-Za-z0-9][A-Za-z0-9_-]{0,48}$')][string]$RunId
)
$ErrorActionPreference = 'Stop'
Push-Location -LiteralPath $PSScriptRoot
try {
    $python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
    if (-not (Test-Path -LiteralPath $python)) {throw 'Run setup.ps1 first'}
    $argsV2 = @('-X','utf8','-m','src.pipeline')
    if ($RunId) {$argsV2 += @('--run-id',$RunId)}
    if ($Resume) {$argsV2 += '--resume'}
    if ($Smoke) {$argsV2 += '--smoke'}
    & $python @argsV2
    if ($LASTEXITCODE -ne 0) {throw "Pipeline stopped. Review results log, then retry with -Resume. Exit $LASTEXITCODE"}
}
finally {Pop-Location}
