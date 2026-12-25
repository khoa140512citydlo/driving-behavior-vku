param([switch]$Package)
$ErrorActionPreference = 'Stop'
Push-Location -LiteralPath $PSScriptRoot
try {
    $python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
    if (-not (Test-Path -LiteralPath $python)) {throw 'Run setup.ps1 first.'}
    if (-not (Test-Path -LiteralPath 'results\qmv1\website_verification.json')) {
        throw 'Run the full base study with run_pipeline.ps1 -RunId qmv1 first.'
    }
    $current = Get-Content website\public\data\index.json -Encoding UTF8 -Raw | ConvertFrom-Json
    if ($current.run_id -ne 'qmv1' -or $current.smoke) {
        throw 'Restore qmv1 before running this experiment. Use run_pipeline.ps1 -Resume -RunId qmv1.'
    }
    function Invoke-StudyModule {
        param([string]$Module,[string[]]$Options)
        Write-Host "Running $Module"
        & $python -X utf8 -m $Module @Options
        if ($LASTEXITCODE -ne 0) {throw "$Module failed with exit code $LASTEXITCODE"}
    }
    $paths = @('--base','results/qmv1','--out','results/qm21')
    Invoke-StudyModule 'src.et21' $paths
    Invoke-StudyModule 'src.bands' @('--base','results/qmv1','--out','results/qm21/bands')
    Invoke-StudyModule 'src.verify_upgrade' $paths
    Invoke-StudyModule 'src.causality21' $paths
    Invoke-StudyModule 'src.lab21' $paths
    Invoke-StudyModule 'src.diagnose21' @('--out','results/qm21')
    Invoke-StudyModule 'pytest' @('-q')
    Push-Location -LiteralPath website
    try {
        & npm.cmd run build
        if ($LASTEXITCODE -ne 0) {throw 'Build failed'}
        & $python -X utf8 check.py
        if ($LASTEXITCODE -ne 0) {throw 'Browser tests failed'}
    } finally {Pop-Location}
    if ($Package) {Invoke-StudyModule 'src.package_demo' @('--lab')}
    Invoke-StudyModule 'src.snapshot' @('--run-dir','results/qm21','--reference','results/qmv1')
    Write-Host 'Verified V2.1, results/qm21. Run start_website.ps1 to open the local demo.'
} finally {Pop-Location}
