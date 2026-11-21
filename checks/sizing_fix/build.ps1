$ErrorActionPreference='Stop'
$project=Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
$mql='C:\Users\HP\AppData\Roaming\MetaQuotes\Terminal\D0E8209F77C8CF37AD8BF550E51FF075\MQL5'
Copy-Item -LiteralPath (Join-Path $project 'ORB_Sizing.mqh') -Destination (Join-Path $mql 'Include\ORB_Sizing.mqh')
$targets=@((Join-Path $project 'ORB_EA.mq5'),(Join-Path $PSScriptRoot 'ORB_Sizing_Units.mq5'))
foreach($source in $targets) {
  $log=Join-Path $PSScriptRoot (([IO.Path]::GetFileNameWithoutExtension($source))+'.compile.log')
  $args='/compile:"{0}" /include:"{1}" /log:"{2}"' -f $source,$mql,$log
  $p=Start-Process -FilePath 'C:\Program Files\MetaTrader 5\MetaEditor64.exe' -ArgumentList $args -WindowStyle Hidden -PassThru
  if(!$p.WaitForExit(60000)) { throw "Compile timeout: $source" }
  $content=Get-Content -LiteralPath $log -Raw
  Write-Output ($content -split '\r?\n' | Where-Object { $_ -match '^Result:' })
  if($content -notmatch 'Result: 0 errors, 0 warnings,') { throw "Compile failed: $log" }
}
Copy-Item -LiteralPath (Join-Path $project 'ORB_EA.mq5') -Destination (Join-Path $mql 'Experts\ORB_EA.mq5')
Copy-Item -LiteralPath (Join-Path $project 'ORB_EA.ex5') -Destination (Join-Path $mql 'Experts\ORB_EA.ex5')
Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'ORB_Sizing_Units.mq5') -Destination (Join-Path $mql 'Scripts\ORB_Sizing_Units.mq5')
Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'ORB_Sizing_Units.ex5') -Destination (Join-Path $mql 'Scripts\ORB_Sizing_Units.ex5')
