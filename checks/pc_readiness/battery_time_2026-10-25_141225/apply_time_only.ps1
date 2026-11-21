# Limited to the user's approved Windows Time sequence. No other system changes.
$ErrorActionPreference='Stop'
$evidenceRoot=$PSScriptRoot
$steps=[System.Collections.Generic.List[object]]::new()
$originalPeers=(Get-ItemProperty -LiteralPath 'HKLM:\SYSTEM\CurrentControlSet\Services\W32Time\Parameters').NtpServer
if($originalPeers -ne 'time.windows.com,0x9'){throw 'Peer list changed since review; stop without changing it.'}
if((Get-Service -Name W32Time).Status -ne 'Running'){throw 'Service state changed; no service restart is authorized.'}

function Run-TimeCommand([string[]]$timeArguments){
    $output=(& "$env:SystemRoot\System32\w32tm.exe" @timeArguments 2>&1 | Out-String)
    $code=$LASTEXITCODE
    $step=[pscustomobject]@{At=(Get-Date).ToString('o');Command=('w32tm '+($timeArguments -join ' '));ExitCode=$code;Output=$output}
    $steps.Add($step)
    $steps | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath (Join-Path $evidenceRoot 'time_steps.json') -Encoding UTF8
    return $step
}
function Read-Status {
    $state=Run-TimeCommand @('/query','/status','/verbose')
    return $state.Output
}
function Valid-Sync([string]$state){
    return ($state -match 'Leap Indicator:\s*0\(' -and $state -match 'Stratum:\s*(?:[1-9]|1[0-5])\s' -and $state -match 'Last Sync Error:\s*0\s')
}
function Wait-Status {
    $state=Read-Status
    for($i=0;$i -lt 3 -and !(Valid-Sync $state);$i++){
        Start-Sleep -Seconds 2
        $state=Read-Status
    }
    return $state
}

try {
    Run-TimeCommand @('/query','/configuration') | Out-Null
    $beforeState=Read-Status
    $first=Run-TimeCommand @('/resync')
    $afterFirst=Wait-Status
    if($first.ExitCode -ne 0 -or !(Valid-Sync $afterFirst)){
        Run-TimeCommand @('/resync','/rediscover') | Out-Null
        $afterDiscover=Wait-Status
    } else {$afterDiscover=$afterFirst}
    $peerChanged=$false
    if(!(Valid-Sync $afterDiscover)){
        # Keep Windows' existing flags; Cloudflare is client mode + fallback-only.
        $newPeers=$originalPeers+' time.cloudflare.com,0xA'
        $configResult=Run-TimeCommand @('/config',('/manualpeerlist:'+$newPeers),'/update')
        if($configResult.ExitCode -ne 0){throw 'Approved peer addition failed; no other configuration change attempted.'}
        $peerChanged=$true
        Run-TimeCommand @('/resync') | Out-Null
        $finalState=Wait-Status
    } else {$finalState=$afterDiscover}
    $finalPeers=(Get-ItemProperty -LiteralPath 'HKLM:\SYSTEM\CurrentControlSet\Services\W32Time\Parameters').NtpServer
    Run-TimeCommand @('/query','/source') | Out-Null
    Run-TimeCommand @('/query','/peers') | Out-Null
    Run-TimeCommand @('/query','/configuration') | Out-Null
    [pscustomobject]@{CompletedAt=(Get-Date).ToString('o');Synchronized=(Valid-Sync $finalState);BeforePeers=$originalPeers;AfterPeers=$finalPeers;PeerChanged=$peerChanged;BeforeStatus=$beforeState;FinalStatus=$finalState;RollbackPeerCommand=('w32tm /config /manualpeerlist:"'+$originalPeers+'" /update');NoServiceRestart=$true;NoReboot=$true;NoMT5Action=$true} |
        ConvertTo-Json -Depth 5 | Set-Content -LiteralPath (Join-Path $evidenceRoot 'time_result.json') -Encoding UTF8
} catch {
    [pscustomobject]@{At=(Get-Date).ToString('o');Error=$_.Exception.Message;BeforePeers=$originalPeers;Steps=$steps} |
        ConvertTo-Json -Depth 7 | Set-Content -LiteralPath (Join-Path $evidenceRoot 'time_error.json') -Encoding UTF8
    exit 1
}
