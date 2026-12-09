param(
    [Parameter(Mandatory=$true)][string]$MQL5Root,
    [string]$MetaEditor = 'C:\Program Files\MetaTrader 5\MetaEditor64.exe',
    [string]$Output = ''
)
$ErrorActionPreference = 'Stop'
if (!(Test-Path -LiteralPath $MetaEditor)) { throw "MetaEditor not found: $MetaEditor" }
if (!(Test-Path -LiteralPath (Join-Path $MQL5Root 'Include\Trade\Trade.mqh'))) {
    throw 'MQL5Root must identify the intended MT5 MQL5 folder.'
}
if ($Output -eq '') { $Output = Join-Path $PSScriptRoot '..\.validation\mql5-review' }
$Output = [IO.Path]::GetFullPath($Output)
$ValidationRoot = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..\.validation'))
if (!$Output.StartsWith($ValidationRoot, [StringComparison]::OrdinalIgnoreCase)) {
    throw 'Build output must stay under repository .validation.'
}
python (Join-Path $PSScriptRoot '..\tools\stage_trb1_mql5.py') --output $Output --mql5 $MQL5Root
if ($LASTEXITCODE -ne 0) { throw 'MQL5 staging failed.' }
$Programs = @('ORB_EA.mq5', 'ORB_Range_Check.mq5', 'tests\ORB_SelfTest.mq5')
foreach ($Relative in $Programs) {
    $Source = Join-Path $Output $Relative
    $Log = Join-Path $Output ('logs\' + [IO.Path]::GetFileNameWithoutExtension($Relative) + '.compile.log')
    New-Item -ItemType Directory -Force -Path (Split-Path $Log) | Out-Null
    $Arguments = '/compile:"{0}" /include:"{1}" /log:"{2}"' -f $Source, (Join-Path $Output 'MQL5'), $Log
    $Process = Start-Process -FilePath $MetaEditor -ArgumentList $Arguments -WindowStyle Hidden -PassThru
    if (!$Process.WaitForExit(60000)) { throw "MetaEditor timed out: $Relative" }
    $Result = Get-Content -LiteralPath $Log -Raw
    if ($Result -notmatch 'Result: 0 errors, 0 warnings,') { throw "MetaEditor failed for $Relative; inspect $Log" }
    Write-Output "$Relative : clean compile"
}
