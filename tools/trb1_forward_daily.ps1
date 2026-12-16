param(
    [Parameter(Mandatory=$true)][string]$Python,
    [Parameter(Mandatory=$true)][string]$ApprovedPlan,
    [Parameter(Mandatory=$true)][string]$TerminalExe,
    [Parameter(Mandatory=$true)][string]$TerminalData,
    [Parameter(Mandatory=$true)][string]$OutputDirectory
)

$ErrorActionPreference = 'Stop'
$Repo = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$PlanPath = (Resolve-Path -LiteralPath $ApprovedPlan).Path
$TerminalExePath = (Resolve-Path -LiteralPath $TerminalExe).Path
$TerminalDataPath = (Resolve-Path -LiteralPath $TerminalData).Path
$Out = [System.IO.Path]::GetFullPath($OutputDirectory)
if ($Out.StartsWith($TerminalDataPath, [System.StringComparison]::OrdinalIgnoreCase)) {
    throw 'Keep reports outside the MT5 terminal data directory.'
}
$RunId = (Get-Content -LiteralPath $PlanPath -Raw | ConvertFrom-Json).run_id
if ($RunId -notmatch '^[A-Za-z0-9_-]{4,24}$') { throw 'Invalid approved run identifier.' }
$RunOut = Join-Path $Out $RunId
$Name = if ($RunId.StartsWith('nosend-')) { 'read_only_dataset.json' } else { 'actual_dataset.json' }
$Dataset = Join-Path $RunOut $Name
$Report = Join-Path $RunOut 'dashboard'
New-Item -ItemType Directory -Path $RunOut -Force | Out-Null

Push-Location $Repo
try {
    & $Python (Join-Path $Repo 'tools\trb1_forward_collect.py') `
        --approved-plan $PlanPath --terminal $TerminalExePath --data-directory $TerminalDataPath --output $Dataset
    if ($LASTEXITCODE -ne 0) { throw "Read-only collection failed with exit code $LASTEXITCODE." }
    & $Python (Join-Path $Repo 'tools\trb1_forward_report.py') `
        --input $Dataset --approved-plan $PlanPath --output $Report
    if ($LASTEXITCODE -ne 0) { throw "Dashboard rendering failed with exit code $LASTEXITCODE." }
    Write-Output (Join-Path $Report 'index.html')
}
finally { Pop-Location }
