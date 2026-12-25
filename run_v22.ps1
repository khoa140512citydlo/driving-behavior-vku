[CmdletBinding()]
param(
    [switch]$Package,
    [ValidateRange(0,999999)]
    [int]$Revision = 0
)

$ErrorActionPreference = 'Stop'
if (($Revision -gt 0) -and (-not $Package)) { throw '-Revision requires -Package.' }
$root = $PSScriptRoot
$python = Join-Path $root '.venv\Scripts\python.exe'
$website = Join-Path $root 'website'
$runId = [DateTime]::UtcNow.ToString('yyyyMMdd_HHmmss_fffffff')
$runDir = Join-Path $root "results\v22\runs\$runId"
$appEvidence = Join-Path $website "evidence\v22\$runId\app"
$runFile = Join-Path $runDir 'run.json'
$utf8 = [System.Text.UTF8Encoding]::new($false)
$oldEncoding = [Console]::OutputEncoding
$oldEvidence = $env:V22_EVIDENCE_DIR
$oldPackaged = $env:V22_PACKAGED
$revisionSuffix = if ($Revision -gt 0) { "_r$Revision" } else { '' }
$archive = Join-Path $root "DrivingBehaviorV2_2_Offline$revisionSuffix.zip"
$receipt = Join-Path $root "results\v22\package$revisionSuffix.json"
$run = [ordered]@{
    id = $runId; started = [DateTime]::UtcNow.ToString('o'); status = 'running'
    package = $Package.IsPresent; revision = $Revision; appEvidence = $appEvidence
    steps = [System.Collections.Generic.List[object]]::new()
    exit_code = 1
}
$clock = [System.Diagnostics.Stopwatch]::StartNew()

function Save-DrivingV22Run {
    $json = ConvertTo-Json -InputObject $run -Depth 8
    [System.IO.File]::WriteAllText($runFile,$json,$utf8)
}

function Invoke-DrivingV22Step {
    param(
        [Parameter(Mandatory)][string]$Name,
        [Parameter(Mandatory)][string]$Directory,
        [Parameter(Mandatory)][string]$Executable,
        [Parameter(Mandatory)][string[]]$Arguments
    )
    $log = Join-Path $runDir "$Name.log"
    $step = [ordered]@{
        name = $Name; directory = $Directory; executable = $Executable
        arguments = $Arguments; log = $log; started = [DateTime]::UtcNow.ToString('o')
        status = 'running'; exit_code = 1
    }
    $run.steps.Add($step)
    Save-DrivingV22Run
    $elapsed = [System.Diagnostics.Stopwatch]::StartNew()
    Write-Host "[$Name] $Executable $($Arguments -join ' ')"
    $writer = [System.IO.StreamWriter]::new($log,$false,$utf8)
    $writer.AutoFlush = $true
    Push-Location -LiteralPath $Directory
    try {
        if (-not (Test-Path -LiteralPath $Executable -PathType Leaf)) { throw "Missing $Executable" }
        # In Windows PowerShell native warnings may arrive as ErrorRecords even on success.
        # Preserve both output streams and use the native exit code for the stage outcome.
        $savedPreference = $ErrorActionPreference
        try {
            $ErrorActionPreference = 'Continue'
            & $Executable @Arguments 2>&1 | ForEach-Object {
                $text = $_.ToString()
                $writer.WriteLine($text)
                Write-Host $text
            }
            $step.exit_code = [int]$LASTEXITCODE
        } finally {
            $ErrorActionPreference = $savedPreference
        }
        if ($step.exit_code -ne 0) {
            throw "Stage $Name failed with code $($step.exit_code). See $log"
        }
        $step.status = 'passed'
    } catch {
        $step.status = 'failed'
        $step.error = $_.Exception.Message
        $writer.WriteLine($step.error)
        if ($step.exit_code -ne 0) { $run.exit_code = $step.exit_code }
        throw
    } finally {
        Pop-Location
        $writer.Dispose()
        $step.ended = [DateTime]::UtcNow.ToString('o')
        $step.seconds = [Math]::Round($elapsed.Elapsed.TotalSeconds,3)
        $step.log_sha256 = (Get-FileHash -LiteralPath $log -Algorithm SHA256).Hash.ToLowerInvariant()
        Save-DrivingV22Run
    }
}

New-Item -ItemType Directory -Path $runDir | Out-Null
Write-Host "V2.2 run log: $runFile"
try {
    [Console]::OutputEncoding = $utf8
    $env:V22_EVIDENCE_DIR = $appEvidence
    $env:V22_PACKAGED = $null
    Save-DrivingV22Run
    Invoke-DrivingV22Step '01-export' $root $python @('-X','utf8','-m','src.v22')
    $run.verification_sha256 = (Get-FileHash -LiteralPath (Join-Path $root 'results\v22\verification.json') -Algorithm SHA256).Hash.ToLowerInvariant()
    Invoke-DrivingV22Step '02-pytest' $root $python @('-X','utf8','-m','pytest','-q')
    $npm = (Get-Command npm.cmd -CommandType Application -ErrorAction Stop | Select-Object -First 1).Source
    Invoke-DrivingV22Step '03-build' $website $npm @('run','build')
    New-Item -ItemType Directory -Path $appEvidence | Out-Null
    $browserOutput = Join-Path $runDir 'playwright-app'
    Invoke-DrivingV22Step '04-browser' $website $python @('-X','utf8','check.py','--output',$browserOutput)
    $shots = @(Get-ChildItem -LiteralPath $appEvidence -File -Filter '*.png')
    if ($shots.Count -eq 0) { throw "No app screenshots in $appEvidence" }
    $run.screenshots = @{}
    foreach ($shot in $shots) {
        $run.screenshots[$shot.Name] = (Get-FileHash -LiteralPath $shot.FullName -Algorithm SHA256).Hash.ToLowerInvariant()
    }
    if ($Package) {
        Invoke-DrivingV22Step '05-package' $root $python @('-X','utf8','-m','src.package22','--revision',"$Revision")
        $run.archive = $archive
        $run.sha256 = (Get-FileHash -LiteralPath $archive -Algorithm SHA256).Hash.ToLowerInvariant()
        $expected = Get-Content -LiteralPath $receipt -Raw -Encoding UTF8 | ConvertFrom-Json
        if ($run.sha256 -ne $expected.sha256) { throw 'Published ZIP hash mismatch' }
        Invoke-DrivingV22Step '06-unpacked' $root $python @('-X','utf8','-m','src.check_package22','--revision',"$Revision",'--run-id',$runId)
        $run.unpacked = Join-Path $runDir 'unpacked.json'
        $checked = Get-Content -LiteralPath $run.unpacked -Raw -Encoding UTF8 | ConvertFrom-Json
        if ($checked.status -ne 'passed' -or $checked.sha256 -ne $run.sha256 -or -not $checked.server_stopped) {
            throw 'Unpacked ZIP failed its integrity, browser or shutdown check'
        }
        Write-Host "ZIP: $archive SHA-256 $($run.sha256)"
    }
    $run.status = 'passed'
    $run.exit_code = 0
} catch {
    $run.status = 'failed'
    $run.error = $_.Exception.Message
    Write-Host $run.error -ForegroundColor Red
} finally {
    $env:V22_EVIDENCE_DIR = $oldEvidence
    $env:V22_PACKAGED = $oldPackaged
    [Console]::OutputEncoding = $oldEncoding
    $run.ended = [DateTime]::UtcNow.ToString('o')
    $run.seconds = [Math]::Round($clock.Elapsed.TotalSeconds,3)
    Save-DrivingV22Run
    Write-Host "V2.2 $($run.status) in $($run.seconds) s. $runFile"
}
exit $run.exit_code

