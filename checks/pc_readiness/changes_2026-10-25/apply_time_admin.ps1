# Approved A3 only. Administrator consent is required by Windows.
# No MT5 operations, power changes, update changes, source changes, or reboot.
$ErrorActionPreference='Stop'
$outputPath=Join-Path $PSScriptRoot 'time_admin_result.json'
$record=[ordered]@{started_UTC=[DateTimeOffset]::UtcNow.ToString('o');approved_action='A3 Windows Time Automatic + start + resync existing peer'}
try {
    $principal=[Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()
    if(!$principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {throw 'Windows administrator consent was not granted'}
    $record.before=Get-CimInstance Win32_Service -Filter "Name='W32Time'" | Select-Object Name,State,StartMode
    $record.peer_before=(Get-ItemProperty -LiteralPath 'HKLM:\SYSTEM\CurrentControlSet\Services\W32Time\Parameters' -Name NtpServer).NtpServer
    Set-Service -Name W32Time -StartupType Automatic
    Start-Service -Name W32Time
    (Get-Service W32Time).WaitForStatus([ServiceProcess.ServiceControllerStatus]::Running,[TimeSpan]::FromSeconds(20))
    $ErrorActionPreference='Continue'
    $record.resync_output=(& w32tm.exe /resync 2>&1 | Out-String).Trim()
    $record.resync_exit=$LASTEXITCODE
    $record.status_output=(& w32tm.exe /query /status /verbose 2>&1 | Out-String).Trim()
    $record.status_exit=$LASTEXITCODE
    $record.source_output=(& w32tm.exe /query /source 2>&1 | Out-String).Trim()
    $record.source_exit=$LASTEXITCODE
    $ErrorActionPreference='Stop'
    $record.after=Get-CimInstance Win32_Service -Filter "Name='W32Time'" | Select-Object Name,State,StartMode
    $record.peer_after=(Get-ItemProperty -LiteralPath 'HKLM:\SYSTEM\CurrentControlSet\Services\W32Time\Parameters' -Name NtpServer).NtpServer
    $record.peer_unchanged=$record.peer_before -eq $record.peer_after
    $record.success=$record.after.State -eq 'Running' -and $record.after.StartMode -eq 'Auto' -and $record.resync_exit -eq 0 -and $record.peer_unchanged
} catch {
    $record.success=$false
    $record.error=$_.Exception.Message
} finally {
    $record.finished_UTC=[DateTimeOffset]::UtcNow.ToString('o')
    $record | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath $outputPath -Encoding utf8
}
if(!$record.success) {exit 2}
