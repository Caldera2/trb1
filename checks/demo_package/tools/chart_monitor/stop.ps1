$ErrorActionPreference = 'Stop'
$monitorRuntime = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../../logs/chart_monitor_6533241'))
if (-not (Test-Path -LiteralPath $monitorRuntime)) { Write-Output 'Monitor has not been started.'; exit 0 }
[IO.File]::WriteAllText((Join-Path $monitorRuntime 'stop.request'), [DateTime]::UtcNow.ToString('o'))
Write-Output 'Requested a graceful monitor stop. MT5 and its orders are left untouched.'
