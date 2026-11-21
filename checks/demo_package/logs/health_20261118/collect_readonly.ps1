$ErrorActionPreference = 'Stop'
$dataRoot = 'C:\Users\HP\AppData\Roaming\MetaQuotes\Terminal\D0E8209F77C8CF37AD8BF550E51FF075'
$workspace = 'C:\Users\HP\OneDrive\Desktop\trb1'
$profileName = 'ORB_Forward_Frozen_20261116_active'
$outputDirectory = $PSScriptRoot
$experts = Get-Content -LiteralPath (Join-Path $dataRoot 'MQL5\Logs\20261118.log')
$journal = Get-Content -LiteralPath (Join-Path $dataRoot 'logs\20261118.log')
$equity = Get-Content -LiteralPath (Join-Path $dataRoot 'MQL5\Files\equity_log_2026-11.csv') -Tail 3
$instances = foreach ($symbol in @('EURUSD', 'GBPUSD', 'USDJPY')) {
    $chart = Get-ChildItem -LiteralPath (Join-Path $dataRoot "MQL5\Profiles\Charts\$profileName") -Filter '*.chr' |
        Where-Object {
            $content = Get-Content -LiteralPath $_.FullName -Raw
            $content -match "(?m)^symbol=$symbol\r?$" -and
            $content -match '(?m)^path=Experts\\ORB_EA\.ex5\r?$'
        }
    if (@($chart).Count -ne 1) { throw "Expected one saved ORB chart for $symbol" }
    $content = Get-Content -LiteralPath $chart.FullName -Raw
    $inputBlock = [regex]::Match($content, '(?s)<inputs>\s*(.*?)\s*</inputs>').Groups[1].Value
    $loaded = @{}
    foreach ($line in ($inputBlock -split '\r?\n')) {
        if ($line -match '^(Inp[^=]+)=(.*)$') { $loaded[$matches[1]] = $matches[2].Trim() }
    }
    $frozen = @{}
    foreach ($line in Get-Content -LiteralPath (Join-Path $workspace "checks\demo_package\settings\ORB_${symbol}_DEMO.set")) {
        if ($line -match '^(Inp[^=]+)=(.*)$') { $frozen[$matches[1]] = ($matches[2] -split '\|\|')[0].Trim() }
    }
    $differences = @(
        foreach ($key in @(@($loaded.Keys) + @($frozen.Keys) | Sort-Object -Unique)) {
            if (!$loaded.ContainsKey($key) -or !$frozen.ContainsKey($key) -or $loaded[$key] -cne $frozen[$key]) {
                [pscustomobject]@{ Input = $key; Saved = $loaded[$key]; Frozen = $frozen[$key] }
            }
        }
    )
    [pscustomobject]@{
        Symbol = $symbol
        ChartFile = $chart.Name
        SavedChartTimeframe = [regex]::Match($content, '(?m)^period_size=(\d+)').Groups[1].Value
        InputCount = $loaded.Count
        Magic = $loaded['InpMagic']
        RiskPercent = $loaded['InpRiskPercent']
        EMAFilter = $loaded['InpEMAFilter']
        MaxTrades = $loaded['InpMaxTrades']
        Differences = $differences
        TodayLog = @($experts | Where-Object { $_ -match "ORB \[$symbol /" })
    }
}
Add-Type -AssemblyName UIAutomationClient
$process = Get-Process terminal64
$processCondition = New-Object System.Windows.Automation.PropertyCondition([System.Windows.Automation.AutomationElement]::ProcessIdProperty, $process.Id)
$main = [System.Windows.Automation.AutomationElement]::RootElement.FindAll([System.Windows.Automation.TreeScope]::Children, $processCondition) |
    Where-Object { $_.Current.ClassName -eq 'MetaQuotes::MetaTrader::5.00' } |
    Select-Object -First 1
if (!$main -or $main.Current.Name -notlike '5636781 - Headway-Demo: Demo Account*') { throw 'Expected demo terminal not found' }
$nameCondition = New-Object System.Windows.Automation.PropertyCondition([System.Windows.Automation.AutomationElement]::NameProperty, 'Algo Trading')
$algoButton = $main.FindFirst([System.Windows.Automation.TreeScope]::Descendants, $nameCondition)
$algoState = $algoButton.GetCurrentPattern([System.Windows.Automation.TogglePattern]::Pattern).Current.ToggleState.ToString()
$binary = Join-Path $dataRoot 'MQL5\Experts\ORB_EA.ex5'
$snapshot = [pscustomobject]@{
    ObservedLagos = (Get-Date).ToString('o')
    PID = $process.Id
    Title = $main.Current.Name
    AlgoTrading = $algoState
    BinarySHA256 = (Get-FileHash -LiteralPath $binary -Algorithm SHA256).Hash.ToLowerInvariant()
    BinaryBytes = (Get-Item -LiteralPath $binary).Length
    StartupProfile = $profileName
    ConfigurationEvidence = 'Saved startup profile plus today''s uninterrupted EA initialization log; no current Inputs dialog enumeration is claimed.'
    Instances = @($instances)
    RecentEquityRows = @($equity)
    ConnectionLosses = @($journal | Where-Object { $_ -match 'connection to Headway-Demo lost' })
    OrderMessages = @($journal | Where-Object { $_ -match '\tTrades\t' -and $_ -notmatch 'use MetaTrader VPS Hosting Service' })
    Changes = @('Restored the MT5 main window from minimized to maximized for a visible permission check. No trading settings, orders, binaries or MT5 data files changed.')
}
$snapshot | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath (Join-Path $outputDirectory 'snapshot.json') -Encoding UTF8
$experts | Set-Content -LiteralPath (Join-Path $outputDirectory 'experts_snapshot.log') -Encoding UTF8
$journal | Set-Content -LiteralPath (Join-Path $outputDirectory 'journal_snapshot.log') -Encoding UTF8
$equity | Set-Content -LiteralPath (Join-Path $outputDirectory 'recent_equity_rows.csv') -Encoding UTF8
[pscustomobject]@{
    ObservedLagos = $snapshot.ObservedLagos
    AlgoTrading = $algoState
    BinarySHA256 = $snapshot.BinarySHA256
    Instances = @($instances | Select-Object Symbol, InputCount, SavedChartTimeframe, Magic, Differences)
    ConnectionLossCount = $snapshot.ConnectionLosses.Count
    OrderMessageCount = $snapshot.OrderMessages.Count
    LatestEquityRow = $equity[-1]
} | ConvertTo-Json -Depth 5
