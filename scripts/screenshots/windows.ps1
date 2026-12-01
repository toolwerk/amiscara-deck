# Pictures of the Windows app icon for the review of a pull request, on the
# own Windows runner (ci-win-01) in its logged-in session. Windows PowerShell
# 5.1, ASCII only (it reads files without BOM as ANSI).
#
#   powershell -NoProfile -ExecutionPolicy Bypass -File scripts\screenshots\windows.ps1 <out dir> <dir with the NSIS setup>
#
# Writes only windows, never the whole screen (no other window, no runner
# console on the pictures):
#   windows-setup-fenster.png                    setup window, first page, then cancelled
#   windows-taskleiste-100-hell.png, -dunkel.png taskbar only, main window open, 100 %
#   windows-startmenue-hell.png, -dunkel.png     Start window, search "Amiscara"
#   windows-explorer-details-hell.png, -dunkel.png          file list of the install folder, view Details
#   windows-explorer-grosse-symbole-hell.png, -dunkel.png   file list, large icons
#   windows-bericht.txt                          what worked, what not, and why
# The Explorer pictures show only the file list: no address bar, no
# navigation pane, so no user folder and no user name. A window that covers
# almost the whole screen is not saved.
#
# Touches the machine only for the time of the run: installs for the current
# user, starts the app with a data folder of its own (no daemon, no hooks),
# switches light and dark mode and back, quits and uninstalls the app. An
# existing install stops the run before anything changes. The main window
# opens through the tray menu; when the tray icon is not in the visible part
# of the taskbar (overflow), there is no taskbar picture. Names no user, no
# machine: the report is public.
param([string]$Out, [string]$Packages)
$ErrorActionPreference = 'Stop'
New-Item -ItemType Directory -Force -Path $Out | Out-Null
$Out = (Resolve-Path $Out).Path
$report = Join-Path $Out 'windows-bericht.txt'
function Say($t) { Write-Output $t; Add-Content -Path $report -Value $t -Encoding UTF8 }

Add-Type -AssemblyName System.Windows.Forms, System.Drawing, UIAutomationClient, UIAutomationTypes
Add-Type @'
using System;
using System.Runtime.InteropServices;
public static class Native {
    [DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
    [DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y);
    [DllImport("user32.dll")] public static extern void mouse_event(uint f, uint x, uint y, uint d, UIntPtr e);
    [DllImport("user32.dll")] public static extern void keybd_event(byte k, byte s, uint f, UIntPtr e);
    [DllImport("user32.dll", CharSet = CharSet.Auto)]
    public static extern IntPtr SendMessageTimeout(IntPtr h, uint m, UIntPtr w, string l, uint f, uint t, out UIntPtr r);
    [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")] public static extern bool PostMessage(IntPtr h, uint m, IntPtr w, IntPtr l);
    [StructLayout(LayoutKind.Sequential)] public struct RECT { public int Left, Top, Right, Bottom; }
    [DllImport("dwmapi.dll")] public static extern int DwmGetWindowAttribute(IntPtr h, int a, out RECT r, int s);
}
'@
[Native]::SetProcessDPIAware() | Out-Null

# Saves the screen area of one window or element, never more.
function ShotRect($name, [int]$x, [int]$y, [int]$w, [int]$h, [switch]$AllowWide) {
    $s = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds
    $x0 = [Math]::Max($x, 0); $y0 = [Math]::Max($y, 0)
    $w = [Math]::Min($x + $w, $s.Width) - $x0; $h = [Math]::Min($y + $h, $s.Height) - $y0
    if ($w -le 0 -or $h -le 0) { Say "picture $name : window not on screen, not saved"; return }
    if (-not $AllowWide -and ($w * $h) -gt (0.9 * $s.Width * $s.Height)) {
        Say "picture $name : window covers the whole screen, not saved"
        return
    }
    $bmp = New-Object System.Drawing.Bitmap $w, $h
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $g.CopyFromScreen($x0, $y0, 0, 0, (New-Object System.Drawing.Size $w, $h))
    $bmp.Save((Join-Path $Out "$name.png"), [System.Drawing.Imaging.ImageFormat]::Png)
    $g.Dispose(); $bmp.Dispose()
    Say "picture: $name"
}

function ShotWindow($name, [IntPtr]$hwnd) {
    $r = New-Object Native+RECT
    if ($hwnd -eq [IntPtr]::Zero -or [Native]::DwmGetWindowAttribute($hwnd, 9, [ref]$r, 16) -ne 0) {
        Say "picture $name : no window, not saved"
        return
    }
    ShotRect $name $r.Left $r.Top ($r.Right - $r.Left) ($r.Bottom - $r.Top)
}

function ShotElement($name, $element) {
    $r = $element.Current.BoundingRectangle
    ShotRect $name ([int]$r.X) ([int]$r.Y) ([int]$r.Width) ([int]$r.Height)
}

function Click($x, $y, [switch]$Right) {
    [Native]::SetCursorPos([int]$x, [int]$y) | Out-Null
    if ($Right) { $d = 0x0008; $u = 0x0010 } else { $d = 0x0002; $u = 0x0004 }
    [Native]::mouse_event($d, 0, 0, 0, [UIntPtr]::Zero)
    [Native]::mouse_event($u, 0, 0, 0, [UIntPtr]::Zero)
}

function Key([byte]$k) {
    [Native]::keybd_event($k, 0, 0, [UIntPtr]::Zero)
    [Native]::keybd_event($k, 0, 2, [UIntPtr]::Zero)
}

$personalize = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Themes\Personalize'
function SetLight([int]$v) {
    Set-ItemProperty $personalize -Name SystemUsesLightTheme -Value $v -Type DWord
    Set-ItemProperty $personalize -Name AppsUseLightTheme -Value $v -Type DWord
    $r = [UIntPtr]::Zero
    [Native]::SendMessageTimeout([IntPtr]0xffff, 0x1A, [UIntPtr]::Zero, 'ImmersiveColorSet', 2, 5000, [ref]$r) | Out-Null
    Start-Sleep -Seconds 3
}

# Checks before anything changes.
$session = (Get-Process -Id $PID).SessionId
if ($session -eq 0 -or -not (Get-Process explorer -ErrorAction SilentlyContinue | Where-Object SessionId -eq $session)) {
    Say 'stopped: no logged-in desktop session, nothing changed'
    exit 1
}
$dir = Join-Path $env:LOCALAPPDATA 'Amiscara Deck'
if (Test-Path $dir) {
    Say 'stopped: Amiscara Deck is installed already, nothing changed'
    exit 1
}
$setup = Get-ChildItem -Path $Packages -Recurse -Filter '*-setup.exe' | Select-Object -First 1
if (-not $setup) {
    Say 'stopped: no NSIS setup found, nothing changed'
    exit 1
}
$dpi = (Get-ItemProperty 'HKCU:\Control Panel\Desktop\WindowMetrics' -Name AppliedDPI -ErrorAction SilentlyContinue).AppliedDPI
Say "scale 100 %: $([bool]($dpi -eq 96 -or -not $dpi))"

$saved = Get-ItemProperty $personalize
$data = Join-Path $env:TEMP ("deck-pictures-" + [guid]::NewGuid())
$app = $null
try {
    # Setup window: first page, then cancelled before anything is installed.
    $p = Start-Process $setup.FullName -PassThru
    Start-Sleep -Seconds 6
    $p.Refresh()
    ShotWindow 'windows-setup-fenster' $p.MainWindowHandle
    Stop-Process -Id $p.Id -Force -ErrorAction SilentlyContinue
    Start-Sleep -Seconds 2

    Start-Process $setup.FullName -ArgumentList '/S' -Wait
    $exe = Join-Path $dir 'amiscara-deck-desktop.exe'
    if (-not (Test-Path $exe)) { throw 'setup did not install amiscara-deck-desktop.exe' }
    Say 'installed'

    New-Item -ItemType Directory -Force -Path $data | Out-Null
    $env:DECK_DATA_DIR = $data
    $app = Start-Process $exe -PassThru
    Start-Sleep -Seconds 8
    # The panel stays on top of every window: hide it (closing only hides it).
    $app.Refresh()
    if ($app.MainWindowHandle -ne [IntPtr]::Zero) { [Native]::PostMessage($app.MainWindowHandle, 0x0010, [IntPtr]::Zero, [IntPtr]::Zero) | Out-Null }
    Start-Sleep -Seconds 1

    # Main window through the tray menu, only from the visible tray.
    $mainOpen = $false
    $root = [System.Windows.Automation.AutomationElement]::RootElement
    $trayCond = New-Object System.Windows.Automation.PropertyCondition ([System.Windows.Automation.AutomationElement]::ClassNameProperty), 'Shell_TrayWnd'
    $taskbar = $root.FindFirst([System.Windows.Automation.TreeScope]::Children, $trayCond)
    $icon = $null
    if ($taskbar) {
        $buttons = $taskbar.FindAll([System.Windows.Automation.TreeScope]::Descendants, [System.Windows.Automation.Condition]::TrueCondition)
        foreach ($b in $buttons) {
            $n = $b.Current.Name
            if ($n -and ($n -like '*amiscara-deckd*' -or $n -like '*Amiscara Deck*')) { $icon = $b; break }
        }
    }
    if (-not $icon) {
        Say 'taskbar: tray icon not in the visible part of the taskbar (overflow), no taskbar picture'
    } else {
        $r = $icon.Current.BoundingRectangle
        Click ($r.X + $r.Width / 2) ($r.Y + $r.Height / 2) -Right
        Start-Sleep -Seconds 2
        $names = @('Open main window', ('Hauptfenster ' + [char]0x00F6 + 'ffnen'))
        $itemCond = New-Object System.Windows.Automation.PropertyCondition ([System.Windows.Automation.AutomationElement]::ControlTypeProperty), ([System.Windows.Automation.ControlType]::MenuItem)
        $item = $root.FindAll([System.Windows.Automation.TreeScope]::Descendants, $itemCond) | Where-Object { $names -contains $_.Current.Name } | Select-Object -First 1
        if ($item) {
            $ir = $item.Current.BoundingRectangle
            Click ($ir.X + $ir.Width / 2) ($ir.Y + $ir.Height / 2)
            Start-Sleep -Seconds 3
            $mainOpen = $true
            Say 'main window: opened through the tray menu'
        } else {
            Key 0x1B
            Say 'taskbar: menu item "Open main window" not found, no taskbar picture'
        }
    }

    foreach ($mode in @('hell', 'dunkel')) {
        if ($mode -eq 'hell') { SetLight 1 } else { SetLight 0 }
        if ($mainOpen -and $taskbar) { ShotRect "windows-taskleiste-100-$mode" ([int]$taskbar.Current.BoundingRectangle.X) ([int]$taskbar.Current.BoundingRectangle.Y) ([int]$taskbar.Current.BoundingRectangle.Width) ([int]$taskbar.Current.BoundingRectangle.Height) -AllowWide }

        Key 0x5B
        Start-Sleep -Seconds 2
        [System.Windows.Forms.SendKeys]::SendWait('Amiscara')
        Start-Sleep -Seconds 3
        ShotWindow "windows-startmenue-$mode" ([Native]::GetForegroundWindow())
        Key 0x1B
        Start-Sleep -Seconds 1

        $shell = New-Object -ComObject Shell.Application
        $shell.Open($dir)
        Start-Sleep -Seconds 3
        $window = $shell.Windows() | Where-Object { $_.Document -and $_.Document.Folder.Self.Path -eq $dir } | Select-Object -First 1
        if ($window) {
            $explorer = [System.Windows.Automation.AutomationElement]::FromHandle([IntPtr]$window.HWND)
            $listCond = New-Object System.Windows.Automation.PropertyCondition ([System.Windows.Automation.AutomationElement]::ClassNameProperty), 'UIItemsView'
            $window.Document.CurrentViewMode = 4
            Start-Sleep -Seconds 2
            $list = $explorer.FindFirst([System.Windows.Automation.TreeScope]::Descendants, $listCond)
            if ($list) { ShotElement "windows-explorer-details-$mode" $list } else { Say "explorer ($mode): file list not found, not saved" }
            $window.Document.CurrentViewMode = 1
            $window.Document.IconSize = 96
            Start-Sleep -Seconds 2
            $list = $explorer.FindFirst([System.Windows.Automation.TreeScope]::Descendants, $listCond)
            if ($list) { ShotElement "windows-explorer-grosse-symbole-$mode" $list } else { Say "explorer ($mode): file list not found, not saved" }
            $window.Quit()
        } else {
            Say "explorer ($mode): window of the install folder not found"
        }
    }
} catch {
    Say "failed: $($_.Exception.Message)"
    $failed = $true
} finally {
    Set-ItemProperty $personalize -Name SystemUsesLightTheme -Value $saved.SystemUsesLightTheme -Type DWord
    Set-ItemProperty $personalize -Name AppsUseLightTheme -Value $saved.AppsUseLightTheme -Type DWord
    $r = [UIntPtr]::Zero
    [Native]::SendMessageTimeout([IntPtr]0xffff, 0x1A, [UIntPtr]::Zero, 'ImmersiveColorSet', 2, 5000, [ref]$r) | Out-Null
    Say 'appearance: back as before'
    Get-Process amiscara-deck-desktop -ErrorAction SilentlyContinue | Stop-Process -Force
    $uninstall = Join-Path $dir 'uninstall.exe'
    if (Test-Path $uninstall) {
        Start-Process $uninstall -ArgumentList '/S' -Wait
        Start-Sleep -Seconds 5
    }
    Say "uninstalled: $(-not (Test-Path (Join-Path $dir 'amiscara-deck-desktop.exe')))"
    Remove-Item -Recurse -Force $data -ErrorAction SilentlyContinue
}
if ($failed) { exit 1 }
