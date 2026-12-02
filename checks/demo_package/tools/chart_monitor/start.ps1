$ErrorActionPreference = 'Stop'
$monitorHome = $PSScriptRoot
$monitorRuntime = [IO.Path]::GetFullPath((Join-Path $monitorHome '../../logs/chart_monitor_6533241'))
$monitorScript = Join-Path $monitorHome 'monitor.py'
$monitorPython = 'C:\Users\HP\AppData\Local\Programs\Python\Python311\pythonw.exe'
New-Item -ItemType Directory -Path $monitorRuntime -Force | Out-Null
$monitorPidPath = Join-Path $monitorRuntime 'monitor.pid'
if (Test-Path -LiteralPath $monitorPidPath) {
    $priorId = [int](Get-Content -LiteralPath $monitorPidPath -Raw)
    $priorProcess = Get-CimInstance Win32_Process -Filter "ProcessId=$priorId" -ErrorAction SilentlyContinue
    if ($priorProcess -and $priorProcess.CommandLine.Contains($monitorScript)) {
        Write-Output "Monitor already running: PID $priorId"
        exit 0
    }
}
$stopRequestPath = Join-Path $monitorRuntime 'stop.request'
if (Test-Path -LiteralPath $stopRequestPath) { Remove-Item -LiteralPath $stopRequestPath }
$monitorProcess = Start-Process -FilePath $monitorPython -ArgumentList @('"' + $monitorScript + '"') -WorkingDirectory $monitorHome -WindowStyle Hidden -RedirectStandardOutput (Join-Path $monitorRuntime 'stdout.log') -RedirectStandardError (Join-Path $monitorRuntime 'stderr.log') -PassThru
Start-Sleep -Seconds 2
if ($monitorProcess.HasExited) { throw 'Monitor exited. Read the runtime stderr.log.' }
Write-Output "Started read-only monitor: PID $($monitorProcess.Id)"
Write-Output "Status: $(Join-Path $monitorRuntime 'status.html')"
