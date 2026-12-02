param([string]$TitleBase64, [string]$MessageBase64)
$ErrorActionPreference = 'Stop'
$titleText = [Text.Encoding]::UTF8.GetString([Convert]::FromBase64String($TitleBase64))
$messageText = [Text.Encoding]::UTF8.GetString([Convert]::FromBase64String($MessageBase64))
try {
    [Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime] | Out-Null
    [Windows.UI.Notifications.ToastNotification, Windows.UI.Notifications, ContentType = WindowsRuntime] | Out-Null
    [Windows.Data.Xml.Dom.XmlDocument, Windows.Data.Xml.Dom.XmlDocument, ContentType = WindowsRuntime] | Out-Null
    $notifier = [Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier('Microsoft.Windows.PowerShell')
    $settingValue = $notifier.Setting
    $settingText = if ($null -eq $settingValue) { 'Unavailable through this Windows projection' } else { $settingValue.ToString() }
    if (($null -ne $settingValue) -and ($settingText -ne 'Enabled')) { throw "Windows notification setting: $settingText" }
    $safeTitle = [Security.SecurityElement]::Escape($titleText)
    $safeMessage = [Security.SecurityElement]::Escape($messageText)
    $xmlDoc = New-Object Windows.Data.Xml.Dom.XmlDocument
    $xmlDoc.LoadXml("<toast duration='long'><visual><binding template='ToastGeneric'><text>$safeTitle</text><text>$safeMessage</text></binding></visual><audio src='ms-winsoundevent:Notification.Default'/></toast>")
    $toast = [Windows.UI.Notifications.ToastNotification]::new($xmlDoc)
    $toast.ExpirationTime = [DateTimeOffset]::Now.AddMinutes(5)
    $notifier.Show($toast)
    @{submitted=$true; method='Windows toast'; setting=$settingText; visibility='Not independently observable'} | ConvertTo-Json -Compress
    Start-Sleep -Seconds 2
} catch {
    $toastError = $_.Exception.Message
    Add-Type -AssemblyName System.Windows.Forms
    Add-Type -AssemblyName System.Drawing
    $tray = New-Object System.Windows.Forms.NotifyIcon
    try {
        $tray.Icon = [Drawing.SystemIcons]::Information
        $tray.Text = 'MT5 read-only monitor'
        $tray.Visible = $true
        $tray.BalloonTipTitle = $titleText
        $tray.BalloonTipText = $messageText
        $tray.ShowBalloonTip(5000)
        [Media.SystemSounds]::Exclamation.Play()
        $finishAt = [DateTime]::UtcNow.AddSeconds(5)
        while ([DateTime]::UtcNow -lt $finishAt) {
            [Windows.Forms.Application]::DoEvents()
            Start-Sleep -Milliseconds 100
        }
        @{submitted=$true; method='Tray balloon and system sound'; toast_error=$toastError; visibility='Not independently observable'} | ConvertTo-Json -Compress
    } finally { $tray.Dispose() }
}
