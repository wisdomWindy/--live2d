param(
  [Parameter(Mandatory=$true)][string]$Psd,
  [Parameter(Mandatory=$true)][string]$OutCmo,
  [Parameter(Mandatory=$true)][string]$ShotDir,
  [string]$Py = "D:\program\python\python.exe"
)
$ErrorActionPreference = "Stop"
. "$PSScriptRoot\gui.ps1"
$ws = New-Object -ComObject WScript.Shell
$blue = Join-Path $PSScriptRoot "click_blue.py"

function Ensure-Focus {
  for ($i = 0; $i -lt 12; $i++) {
    $null = Focus-Cubism
    Start-Sleep -Milliseconds 400
    if (Test-CubismForeground) { return }
  }
  throw "Cubism 无法置前"
}

Ensure-Focus
# 1) Ctrl+O 打开对话框
$ws.SendKeys("^o"); Start-Sleep -Milliseconds 3200
Save-Screenshot -Path (Join-Path $ShotDir "01_open_dialog.png")

# 2) 粘贴 PSD 完整路径
Set-Clipboard -Value $Psd
$ws.SendKeys("^a"); Start-Sleep -Milliseconds 250
$ws.SendKeys("^v"); Start-Sleep -Milliseconds 1200

# 3) 点击蓝色「打开」按钮（第一次可能只导航目录，第二次才真正打开）
& $Py $blue | Write-Output
Start-Sleep -Milliseconds 2500
if (-not (Test-CubismForeground)) { Ensure-Focus }
& $Py $blue | Write-Output
Start-Sleep -Milliseconds 3500
Save-Screenshot -Path (Join-Path $ShotDir "02_model_setting_dialog.png")

# 4) 回车确认「从PSD文件创建模型」
$ws.SendKeys("{ENTER}")
Start-Sleep -Milliseconds 9000
Save-Screenshot -Path (Join-Path $ShotDir "03_created.png")
$title = (Get-CubismProc).MainWindowTitle
Write-Output ("after create title: " + $title)

# 5) Ctrl+Shift+S 另存为
$ws.SendKeys("^+s"); Start-Sleep -Milliseconds 3000
Set-Clipboard -Value $OutCmo
$ws.SendKeys("^a"); Start-Sleep -Milliseconds 250
$ws.SendKeys("^v"); Start-Sleep -Milliseconds 1200
Save-Screenshot -Path (Join-Path $ShotDir "04_save_dialog.png")
& $Py $blue | Write-Output
Start-Sleep -Milliseconds 3000
if (-not (Test-Path $OutCmo)) {
  & $Py $blue | Write-Output
  Start-Sleep -Milliseconds 3000
}
$leaf = Split-Path $OutCmo -Leaf
$t0 = (Get-CubismProc).MainWindowTitle
if ($t0 -notmatch [regex]::Escape($leaf)) {
  # 目标已存在 → 弹出覆盖确认框，默认「是(Y)」
  $ws.SendKeys("{ENTER}")
  Start-Sleep -Milliseconds 4000
}
Save-Screenshot -Path (Join-Path $ShotDir "05_saved.png")
$title2 = (Get-CubismProc).MainWindowTitle
Write-Output ("after save title: " + $title2)
if ((Test-Path $OutCmo) -and ($title2 -match [regex]::Escape($leaf))) { Write-Output ("SAVED " + (Get-Item $OutCmo).Length) } else { Write-Output "MISSING"; exit 2 }