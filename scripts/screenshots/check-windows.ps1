# Reports what the screenshot run can do on this Windows runner. Changes
# nothing: the test screenshot is not kept.
#   powershell -NoProfile -ExecutionPolicy Bypass -File scripts/screenshots/check-windows.ps1 <report file>
param([string]$Report)
function Say($t) { Write-Output $t; Add-Content -Path $Report -Value $t -Encoding UTF8 }
$os = Get-CimInstance Win32_OperatingSystem
Say "host: $env:COMPUTERNAME, user: $env:USERNAME"
Say "os: $($os.Caption) $($os.Version) build $($os.BuildNumber)"
$session = (Get-Process -Id $PID).SessionId
Say "session: $session (0 is the service session without desktop)"
Say "explorer in this session: $([bool](Get-Process explorer -ErrorAction SilentlyContinue | Where-Object SessionId -eq $session))"
$personalize = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Themes\Personalize'
$p = Get-ItemProperty $personalize -ErrorAction SilentlyContinue
Say "light theme: system $($p.SystemUsesLightTheme), apps $($p.AppsUseLightTheme)"
$dpi = Get-ItemProperty 'HKCU:\Control Panel\Desktop\WindowMetrics' -Name AppliedDPI -ErrorAction SilentlyContinue
Say "applied DPI: $($dpi.AppliedDPI) (96 is 100 %, 144 is 150 %)"
Say "existing install: $(Test-Path (Join-Path $env:LOCALAPPDATA 'Amiscara Deck'))"
try {
    Add-Type -AssemblyName System.Windows.Forms, System.Drawing
    $b = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds
    $bmp = New-Object System.Drawing.Bitmap $b.Width, $b.Height
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $g.CopyFromScreen($b.Location, [System.Drawing.Point]::Empty, $b.Size)
    $c = $bmp.GetPixel([int]($b.Width / 2), [int]($b.Height - 5))
    Say "screenshot: ok, $($b.Width)x$($b.Height), pixel near taskbar $c"
    $g.Dispose(); $bmp.Dispose()
} catch {
    Say "screenshot: failed, $($_.Exception.Message)"
}
