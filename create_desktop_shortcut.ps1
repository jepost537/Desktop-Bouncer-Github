# PowerShell script to create a desktop shortcut for Desktop Bouncer

$WScriptShell = New-Object -ComObject WScript.Shell
$Desktop = [System.Environment]::GetFolderPath('Desktop')
$ShortcutPath = Join-Path $Desktop "Desktop Bouncer.lnk"

$Shortcut = $WScriptShell.CreateShortcut($ShortcutPath)
$Shortcut.TargetPath = "python"
$Shortcut.Arguments = "`"$PWD\desktop_bouncer.py`""
$Shortcut.WorkingDirectory = "$PWD"
$Shortcut.Description = "Bouncing Desktop Icon Screensaver"
$Shortcut.IconLocation = "$env:windir\System32\SHELL32.dll,238"
$Shortcut.Save()

Write-Host "Desktop shortcut created successfully at: $ShortcutPath"
Write-Host "Double-click 'Desktop Bouncer' on your desktop to launch the program!"
