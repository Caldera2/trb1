# Read-only PC audit. Only report files in this workspace are written.
$ErrorActionPreference = 'Stop'
$auditRoot = $PSScriptRoot
$auditErrors = [System.Collections.Generic.List[object]]::new()
function Read-Section([string]$section, [scriptblock]$operation) {
    try { & $operation }
    catch {
        $auditErrors.Add([pscustomobject]@{ section=$section; error=$_.Exception.Message })
        return $null
    }
}
function Registry-Values([string]$path) {
    if (!(Test-Path -LiteralPath $path)) { return @{path=$path; exists=$false} }
    $value = Get-ItemProperty -LiteralPath $path
    $result = [ordered]@{path=$path; exists=$true}
    foreach ($property in $value.PSObject.Properties) {
        if ($property.Name -notmatch '^PS') { $result[$property.Name]=$property.Value }
    }
    return $result
}
function Clean-Command([string]$command) {
    return ($command -replace '(?i)(/password[:=]|--password[= ]|password=)([^ ]+)', '$1[REDACTED]')
}
function Native-Read([string]$command,[string[]]$arguments) {
    # Native stderr must be retained as evidence, not abort unrelated read queries.
    $ErrorActionPreference = 'Continue'
    $output = (& $command @arguments 2>&1 | Out-String).Trim()
    return [pscustomobject]@{command=($command+' '+($arguments -join ' ')); exit_code=$LASTEXITCODE; output=$output}
}

$result = [ordered]@{
    audit_UTC = [DateTimeOffset]::UtcNow.ToString('o')
    user_timezone = 'Africa/Lagos'
    scope = 'Read-only system/registry/service/task/file/network queries; no configuration, MT5 or account mutation'
}
$result.computer = Read-Section 'computer' {
    [pscustomobject]@{
        os=(Get-CimInstance Win32_OperatingSystem | Select-Object Caption,Version,BuildNumber,LastBootUpTime)
        hardware=(Get-CimInstance Win32_ComputerSystem | Select-Object Manufacturer,Model,PCSystemType)
        timezone=(Get-TimeZone | Select-Object Id,DisplayName,BaseUtcOffset)
        audit_is_elevated=([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
    }
}
$result.power = Read-Section 'power' {
    $queries = [ordered]@{}
    $queries.active_scheme = Native-Read 'powercfg.exe' @('/getactivescheme')
    $queries.available_states = Native-Read 'powercfg.exe' @('/a')
    $queries.sleep = Native-Read 'powercfg.exe' @('/query','SCHEME_CURRENT','SUB_SLEEP')
    $queries.hibernate_timeout = Native-Read 'powercfg.exe' @('/query','SCHEME_CURRENT','SUB_SLEEP','HIBERNATEIDLE')
    $queries.display = Native-Read 'powercfg.exe' @('/query','SCHEME_CURRENT','SUB_VIDEO','VIDEOIDLE')
    $queries.lid = Native-Read 'powercfg.exe' @('/query','SCHEME_CURRENT','SUB_BUTTONS','LIDACTION')
    $queries.disk = Native-Read 'powercfg.exe' @('/query','SCHEME_CURRENT','SUB_DISK','DISKIDLE')
    $queries.usb_selective_suspend = Native-Read 'powercfg.exe' @('/query','SCHEME_CURRENT','2a737441-1930-4402-8d77-b2bebba308a3','48e6b7a6-50f5-4782-a5d4-53bb8f07e226')
    $queries.wireless_saving = Native-Read 'powercfg.exe' @('/query','SCHEME_CURRENT','19cbb8fa-5279-450e-9fac-8a3d5fedd0c1','12bbebe6-58d6-4636-95bb-3217ef867c1a')
    $queries.requests = Native-Read 'powercfg.exe' @('/requests')
    $queries.hibernate_registry = Registry-Values 'HKLM:\SYSTEM\CurrentControlSet\Control\Power'
    $queries.battery = Get-CimInstance Win32_Battery | Select-Object BatteryStatus,EstimatedChargeRemaining,EstimatedRunTime
    $queries
}
$result.adapter_power = Read-Section 'adapter_power' {
    Get-NetAdapter -Physical | ForEach-Object {
        $adapter = $_
        $management = Read-Section ('adapter_power '+$adapter.Name) {
            Get-NetAdapterPowerManagement -Name $adapter.Name | Select-Object Name,InterfaceDescription,AllowComputerToTurnOffDevice,SelectiveSuspend,DeviceSleepOnDisconnect,D0PacketCoalescing,ArpOffload,NSOffload,RsnRekeyOffload,WakeOnMagicPacket,WakeOnPattern
        }
        $advanced = Read-Section ('adapter_advanced '+$adapter.Name) {
            Get-NetAdapterAdvancedProperty -Name $adapter.Name | Where-Object { $_.DisplayName -match 'power|energy|sleep|green|suspend|saving' } | Select-Object DisplayName,DisplayValue,RegistryKeyword,RegistryValue
        }
        [pscustomobject]@{name=$adapter.Name;description=$adapter.InterfaceDescription;status=$adapter.Status;power=$management;advanced=$advanced}
    }
}
$result.wmi_adapter_power = Read-Section 'wmi_adapter_power' {
    $devices = @(Get-CimInstance Win32_NetworkAdapter | Where-Object {$_.PhysicalAdapter} | Select-Object Name,NetConnectionID,PNPDeviceID)
    $settings = @(Get-CimInstance -Namespace root/wmi -ClassName MSPower_DeviceEnable)
    foreach ($device in $devices) {
        $match = @($settings | Where-Object {$_.InstanceName.StartsWith($device.PNPDeviceID,[StringComparison]::OrdinalIgnoreCase)})
        [pscustomobject]@{name=$device.Name;connection=$device.NetConnectionID;instance=$device.PNPDeviceID;settings=@($match | Select-Object InstanceName,Enable)}
    }
}
$result.updates = Read-Section 'updates' {
    $keys = @(
      'HKLM:\SOFTWARE\Microsoft\WindowsUpdate\UX\Settings',
      'HKLM:\SOFTWARE\Policies\Microsoft\Windows\WindowsUpdate',
      'HKLM:\SOFTWARE\Policies\Microsoft\Windows\WindowsUpdate\AU',
      'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\WindowsUpdate\Auto Update\RebootRequired',
      'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Component Based Servicing\RebootPending',
      'HKLM:\SOFTWARE\Microsoft\WindowsUpdate\Orchestrator\RebootRequired')
    [pscustomobject]@{
        registry=@($keys | ForEach-Object {Registry-Values $_})
        pending_file_rename=(Get-ItemProperty -LiteralPath 'HKLM:\SYSTEM\CurrentControlSet\Control\Session Manager' -Name PendingFileRenameOperations -ErrorAction SilentlyContinue).PendingFileRenameOperations
        windows_update_reboot_required=(New-Object -ComObject Microsoft.Update.SystemInfo).RebootRequired
        services=(Get-Service wuauserv,UsoSvc,BITS,WaaSMedicSvc | Select-Object Name,Status,StartType)
    }
}
$allTasks = Read-Section 'scheduled_tasks' { @(Get-ScheduledTask) }
$result.update_tasks = @($allTasks | Where-Object {$_.TaskPath -match 'UpdateOrchestrator|WindowsUpdate'} | ForEach-Object {
    $task=$_
    $info=Read-Section ('task_info '+$task.TaskPath+$task.TaskName) {Get-ScheduledTaskInfo -InputObject $task}
    [pscustomobject]@{path=$task.TaskPath;name=$task.TaskName;state=[string]$task.State;enabled=$task.Settings.Enabled;
       last_run=$info.LastRunTime;next_run=$info.NextRunTime;last_result=$info.LastTaskResult;
       triggers=@($task.Triggers | Select-Object StartBoundary,EndBoundary,Enabled,DaysOfWeek,WeeksInterval,RandomDelay);
       wake_to_run=$task.Settings.WakeToRun;start_when_available=$task.Settings.StartWhenAvailable}
})
$result.update_events = Read-Section 'update_events' {
    Get-WinEvent -FilterHashtable @{LogName='Microsoft-Windows-WindowsUpdateClient/Operational';StartTime=(Get-Date).AddDays(-14)} -MaxEvents 25 | Select-Object TimeCreated,Id,LevelDisplayName,Message
}
$result.time_sync = Read-Section 'time_sync' {
    [pscustomobject]@{
        service=(Get-CimInstance Win32_Service -Filter "Name='W32Time'" | Select-Object Name,State,StartMode)
        status=(Native-Read 'w32tm.exe' @('/query','/status','/verbose'))
        source=(Native-Read 'w32tm.exe' @('/query','/source'))
        peers=(Native-Read 'w32tm.exe' @('/query','/peers'))
        configuration=(Native-Read 'w32tm.exe' @('/query','/configuration'))
        registry=(Registry-Values 'HKLM:\SYSTEM\CurrentControlSet\Services\W32Time\Parameters')
    }
}
$result.mt5 = Read-Section 'mt5' {
    $processes = @(Get-CimInstance Win32_Process -Filter "Name='terminal64.exe'" | ForEach-Object {
        [pscustomobject]@{pid=$_.ProcessId;executable=$_.ExecutablePath;command=(Clean-Command $_.CommandLine);creation=$_.CreationDate}
    })
    $startup = @(Get-CimInstance Win32_StartupCommand | Where-Object {($_.Name+' '+$_.Command) -match 'terminal64|metatrader|headway'} | ForEach-Object {
        [pscustomobject]@{name=$_.Name;command=(Clean-Command $_.Command);location=$_.Location;user=$_.User}
    })
    $runKeys = @('HKCU:\SOFTWARE\Microsoft\Windows\CurrentVersion\Run','HKCU:\SOFTWARE\Microsoft\Windows\CurrentVersion\RunOnce','HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Run','HKLM:\SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Run')
    $runEntries = @()
    foreach ($key in $runKeys) {
        if (!(Test-Path -LiteralPath $key)) {continue}
        $values=Get-ItemProperty -LiteralPath $key
        $runEntries+=@($values.PSObject.Properties | Where-Object {$_.Name -notmatch '^PS' -and ($_.Name+' '+$_.Value) -match 'terminal64|metatrader|headway'} | ForEach-Object {
            [pscustomobject]@{key=$key;name=$_.Name;command=(Clean-Command ([string]$_.Value))}
        })
    }
    $startupDirs=@([Environment]::GetFolderPath('Startup'),[Environment]::GetFolderPath('CommonStartup'))
    $shell=New-Object -ComObject WScript.Shell
    $shortcuts=@()
    foreach($directory in $startupDirs) {
        foreach($file in @(Get-ChildItem -LiteralPath $directory -File -ErrorAction SilentlyContinue)) {
            $target=$file.FullName
            if($file.Extension -eq '.lnk') {$target=$shell.CreateShortcut($file.FullName).TargetPath}
            if(($file.Name+' '+$target) -match 'terminal64|metatrader|headway') {
                $shortcuts+=[pscustomobject]@{path=$file.FullName;target=$target}
            }
        }
    }
    $tasks=@($allTasks | Where-Object {($_.TaskName+' '+(($_.Actions | ForEach-Object {$_.Execute+' '+$_.Arguments}) -join ' ')) -match 'terminal64|metatrader|headway'} | ForEach-Object {
        [pscustomobject]@{name=$_.TaskName;path=$_.TaskPath;state=[string]$_.State;principal=$_.Principal | Select-Object UserId,LogonType,RunLevel;
          actions=@($_.Actions | ForEach-Object {[pscustomobject]@{executable=$_.Execute;arguments=(Clean-Command $_.Arguments)}});
          triggers=@($_.Triggers | Select-Object StartBoundary,Enabled,CimClass);settings=$_.Settings | Select-Object Enabled,StartWhenAvailable,DisallowStartIfOnBatteries,StopIfGoingOnBatteries,RestartCount,RestartInterval}
    })
    $data='C:\Users\HP\AppData\Roaming\MetaQuotes\Terminal\D0E8209F77C8CF37AD8BF550E51FF075'
    $measure=Get-ChildItem -LiteralPath $data -Recurse -File -Force -ErrorAction SilentlyContinue | Measure-Object Length -Sum
    [pscustomobject]@{processes=$processes;startup_commands=$startup;run_entries=$runEntries;startup_directories=$startupDirs;startup_shortcuts=$shortcuts;startup_tasks=$tasks;
      data_directory=$data;data_bytes=$measure.Sum;data_file_count=$measure.Count;
      disk=(Get-CimInstance Win32_LogicalDisk -Filter "DeviceID='C:'" | Select-Object DeviceID,Size,FreeSpace,FileSystem)}
}
$result.network = Read-Section 'network' {
    [pscustomobject]@{
        profiles=(Get-NetConnectionProfile | Select-Object Name,InterfaceAlias,NetworkCategory,IPv4Connectivity,IPv6Connectivity)
        adapters=(Get-NetAdapter -Physical | Select-Object Name,InterfaceDescription,Status,MediaType,PhysicalMediaType,LinkSpeed)
        ip_config=@(Get-NetIPConfiguration | Where-Object {$_.IPv4DefaultGateway} | ForEach-Object {
            [pscustomobject]@{interface=$_.InterfaceAlias;index=$_.InterfaceIndex;
             IPv4=@($_.IPv4Address | ForEach-Object {$_.IPAddress});
             gateway=@($_.IPv4DefaultGateway | ForEach-Object {$_.NextHop});
             dns=@($_.DNSServer | ForEach-Object {$_.ServerAddresses})}
        })
        dns_servers=(Get-DnsClientServerAddress | Where-Object {$_.ServerAddresses.Count -gt 0} | Select-Object InterfaceAlias,AddressFamily,ServerAddresses)
        wireless=(Native-Read 'netsh.exe' @('wlan','show','interfaces'))
        mt5_sockets=@(foreach($process in $result.mt5.processes) {
            Get-NetTCPConnection -OwningProcess $process.pid -State Established -ErrorAction SilentlyContinue |
               Select-Object LocalAddress,LocalPort,RemoteAddress,RemotePort,State,OwningProcess
        })
    }
}
$result.errors=$auditErrors.ToArray()
$json=$result | ConvertTo-Json -Depth 12
[IO.File]::WriteAllText((Join-Path $auditRoot 'readiness_snapshot.json'),$json,[Text.UTF8Encoding]::new($false))
Write-Output ('Saved readiness_snapshot.json; read sections: '+($result.Keys -join ', '))
Write-Output ('Read failures: '+$auditErrors.Count)
