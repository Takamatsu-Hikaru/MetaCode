$ErrorActionPreference = "Stop"

$repoRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$targetPath = Join-Path $repoRoot "start_metacode.bat"
$desktopPath = [Environment]::GetFolderPath("Desktop")
$shortcutPath = Join-Path $desktopPath "MetaCode.lnk"

if (-not (Test-Path $targetPath)) {
    throw "未找到启动脚本: $targetPath"
}

$wshShell = New-Object -ComObject WScript.Shell
$shortcut = $wshShell.CreateShortcut($shortcutPath)
$shortcut.TargetPath = $targetPath
$shortcut.WorkingDirectory = $repoRoot
$shortcut.IconLocation = "%SystemRoot%\System32\SHELL32.dll,220"
$shortcut.Description = "一键启动 MetaCode 前后端"
$shortcut.Save()

Write-Host "已创建桌面快捷方式: $shortcutPath"
