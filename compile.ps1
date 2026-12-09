param(
    [string]$MetaEditor = 'C:\Program Files\MetaTrader 5\MetaEditor64.exe',
    [string]$MQL5Root = ''
)
$ErrorActionPreference = 'Stop'
if (!(Test-Path -LiteralPath $MetaEditor)) { throw "MetaEditor not found: $MetaEditor" }
if ($MQL5Root -eq '') {
    $terminalRoot = Join-Path $env:APPDATA 'MetaQuotes\Terminal'
    $matches = @(Get-ChildItem -LiteralPath $terminalRoot -Directory | Where-Object {
        Test-Path -LiteralPath (Join-Path $_.FullName 'MQL5\Include\Trade\Trade.mqh')
    })
    if ($matches.Count -ne 1) { throw 'Pass -MQL5Root pointing to the intended terminal MQL5 directory.' }
    $MQL5Root = Join-Path $matches[0].FullName 'MQL5'
}
$programs = @(
    'ORB_EA.mq5'
    'ORB_Range_Check.mq5'
    'tests\ORB_SelfTest.mq5'
    'tests\ORB_V31_Portfolio.mq5'
    'tests\ORB_V31_Restart_Check.mq5'
    'tests\ORB_V31_Chart_Lock.mq5'
    'tests\ORB_V31_Lock_Worker.mq5'
    'tests\ORB_V32_Metal_Catalog.mq5'
    'tests\ORB_V32_Pending_Audit.mq5'
    'tests\ORB_V32_Mixed_Portfolio.mq5'
    'tests\ORB_V32_Demo_Recovery.mq5'
    'tests\ORB_V32_Connection_Probe.mq5'
    'tests\ORB_Forward_Daily_Guard.mq5'
    'tests\ORB_V33_Tick_Export.mq5'
)
foreach ($relative in $programs) {
    $source = Join-Path $PSScriptRoot $relative
    $log = [IO.Path]::ChangeExtension($source, '.compile.log')
    $arguments = '/compile:"{0}" /include:"{1}" /log:"{2}"' -f $source, $MQL5Root, $log
    $process = Start-Process -FilePath $MetaEditor -ArgumentList $arguments -WindowStyle Hidden -PassThru
    if (!$process.WaitForExit(60000)) { throw "Compilation timed out: $relative" }
    $content = Get-Content -LiteralPath $log -Raw
    $summary = ($content -split '\r?\n' | Where-Object { $_ -match '^Result:' }) -join "`n"
    Write-Output "$relative : $summary"
    if ($content -notmatch 'Result: 0 errors, 0 warnings,') { throw "Compilation failed; inspect $log" }
}
