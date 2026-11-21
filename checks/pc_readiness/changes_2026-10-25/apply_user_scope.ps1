# Applies only the approved A1/A5 plan values and A4 per-user Startup shortcut.
# Does not launch/restart MT5, change trading settings, remove files, or reboot.
$ErrorActionPreference = 'Stop'
$changeRoot = $PSScriptRoot
$results = [System.Collections.Generic.List[object]]::new()
function Power-Read([string[]]$arguments) {
    $ErrorActionPreference = 'Continue'
    $output = (& powercfg.exe @arguments 2>&1 | Out-String).Trim()
    [pscustomobject]@{arguments=$arguments;exit=$LASTEXITCODE;output=$output}
}
$plan = Power-Read @('/getactivescheme')
if ($plan.output -notmatch '381b4222-f694-41f0-9685-ff5bb260df2e') { throw 'Active plan changed; stop and inspect before modifying it.' }
$settings = @(
    @{id='lid_ac'; mode='ac'; subgroup='SUB_BUTTONS'; setting='LIDACTION'; value='0'},
    @{id='lid_dc'; mode='dc'; subgroup='SUB_BUTTONS'; setting='LIDACTION'; value='0'},
    @{id='hibernate_dc'; mode='dc'; subgroup='SUB_SLEEP'; setting='HIBERNATEIDLE'; value='0'},
    @{id='disk_idle_ac'; mode='ac'; subgroup='SUB_DISK'; setting='DISKIDLE'; value='0'},
    @{id='usb_suspend_ac'; mode='ac'; subgroup='2a737441-1930-4402-8d77-b2bebba308a3'; setting='48e6b7a6-50f5-4782-a5d4-53bb8f07e226'; value='0'},
    @{id='wifi_saving_dc'; mode='dc'; subgroup='19cbb8fa-5279-450e-9fac-8a3d5fedd0c1'; setting='12bbebe6-58d6-4636-95bb-3217ef867c1a'; value='0'}
)
$before = foreach($entry in $settings) { [pscustomobject]@{id=$entry.id;read=(Power-Read @('/qh','SCHEME_CURRENT',$entry.subgroup,$entry.setting))} }
$before | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath (Join-Path $changeRoot 'power_before.json') -Encoding utf8
foreach ($entry in $settings) {
    $arguments=@(('/set'+$entry.mode+'valueindex'),'SCHEME_CURRENT',$entry.subgroup,$entry.setting,$entry.value)
    $outcome=Power-Read $arguments
    $results.Add([pscustomobject]@{id=$entry.id;operation=$outcome})
}
$results.Add([pscustomobject]@{id='activate_plan';operation=(Power-Read @('/setactive','SCHEME_CURRENT'))})
$after = foreach($entry in $settings) { [pscustomobject]@{id=$entry.id;read=(Power-Read @('/qh','SCHEME_CURRENT',$entry.subgroup,$entry.setting))} }
$after | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath (Join-Path $changeRoot 'power_after.json') -Encoding utf8
$results | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath (Join-Path $changeRoot 'power_apply_results.json') -Encoding utf8

$startupPath=Join-Path ([Environment]::GetFolderPath('Startup')) 'MetaTrader 5.lnk'
$shell=New-Object -ComObject WScript.Shell
$shortcut=$shell.CreateShortcut($startupPath)
if ((Test-Path -LiteralPath $startupPath) -and $shortcut.TargetPath -ne 'C:\Program Files\MetaTrader 5\terminal64.exe') {
    throw 'Existing Startup shortcut points elsewhere; did not overwrite it.'
}
$shortcut.TargetPath='C:\Program Files\MetaTrader 5\terminal64.exe'
$shortcut.WorkingDirectory='C:\Program Files\MetaTrader 5'
$shortcut.Save()
$readback=$shell.CreateShortcut($startupPath)
if($readback.TargetPath -ne 'C:\Program Files\MetaTrader 5\terminal64.exe') {throw 'Startup shortcut readback failed'}
[pscustomobject]@{path=$startupPath;target=$readback.TargetPath;working_directory=$readback.WorkingDirectory;
 arguments=$readback.Arguments;created=$true;launched=$false;requires_interactive_signin=$true} |
 ConvertTo-Json | Set-Content -LiteralPath (Join-Path $changeRoot 'startup_shortcut.json') -Encoding utf8
$results | Select-Object id,@{Name='exit';Expression={$_.operation.exit}}
Write-Output ('Created/verified Startup shortcut; MT5 was not launched: '+$startupPath)
