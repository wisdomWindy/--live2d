param(
  [Parameter(Mandatory=$true)][string]$Psd,
  [Parameter(Mandatory=$true)][string]$OutCmo,
  [Parameter(Mandatory=$true)][string]$ShotDir,
  [int]$WaitMs = 12000
)
$ErrorActionPreference = "Stop"
. "$PSScriptRoot\gui.ps1"
$ws = New-Object -ComObject WScript.Shell

function Ensure-Focus {
  for ($i = 0; $i -lt 10; $i++) {
    $null = Focus-Cubism
    Start-Sleep -Milliseconds 350
    if (Test-CubismForeground) { return }
  }
  throw "Cubism 无法置前"
}
function Send-Cubism([string]$keys, [int]$after = 300) {
  Ensure-Focus
  $ws.SendKeys($keys)
  Start-Sleep -Milliseconds $after
}

# 0) 起始截图
Ensure-Focus
Save-Screenshot -Path (Join-Path $ShotDir "step0_before.png")

# 1) Ctrl+O 打开 PSD
Send-Cubism "^o" 2600
Ensure-Focus
$ws.SendKeys($Psd); Start-Sleep -Milliseconds 1300
Send-Cubism "{ENTER}" 2000
Send-Cubism "{ENTER}" 2600
Save-Screenshot -Path (Join-Path $ShotDir "step1_model_dialog.png")

# 2) 「模型设置」确认：从 PSD 创建模型
Send-Cubism "{ENTER}" ([Math]::Max($WaitMs, 6000))
Save-Screenshot -Path (Join-Path $ShotDir "step2_created.png")

# 3) Ctrl+Shift+S 另存为
Send-Cubism "^+s" 2600
Ensure-Focus
$ws.SendKeys($OutCmo); Start-Sleep -Milliseconds 1400
Send-Cubism "{ENTER}" 2400
Send-Cubism "{ENTER}" 4500
Ensure-Focus
Start-Sleep -Milliseconds 500
Save-Screenshot -Path (Join-Path $ShotDir "step3_saved.png")
$p2 = Get-CubismProc
Write-Output ("title: " + $p2.MainWindowTitle)
if (Test-Path $OutCmo) { Write-Output ("cmo3 OK: " + (Get-Item $OutCmo).Length) } else { Write-Output "cmo3 MISSING"; exit 2 }