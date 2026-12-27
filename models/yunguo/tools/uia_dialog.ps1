param(
  [string]$DialogName = "打开",
  [Parameter(Mandatory=$true)][string]$Path,
  [string]$ButtonName = ""
)
Add-Type -AssemblyName UIAutomationClient, UIAutomationTypes
$A = [System.Windows.Automation.AutomationElement]
$TS = [System.Windows.Automation.TreeScope]

$root = $A::RootElement
$cond = New-Object System.Windows.Automation.PropertyCondition($A::NameProperty, $DialogName)
$dlgs = $root.FindAll($TS::Children, $cond)
if ($dlgs.Count -eq 0) { Write-Output "DIALOG_NOT_FOUND: $DialogName"; exit 1 }
$dlg = $dlgs[$dlgs.Count - 1]
Write-Output ("dialog: " + $dlg.Current.Name + " class=" + $dlg.Current.ClassName)

# 文件名编辑框：AutomationId 1148 (ComboBox 内 Edit) —— 找所有 Edit 控件，取第一个可见可用的
$editCond = New-Object System.Windows.Automation.PropertyCondition($A::ControlTypeProperty, [System.Windows.Automation.ControlType]::Edit)
$edits = $dlg.FindAll($TS::Descendants, $editCond)
$target = $null
foreach ($e in $edits) {
  try {
    $aid = $e.Current.AutomationId
    if ($aid -eq "1148" -or $aid -eq "1001") { $target = $e; break }
  } catch {}
}
if (-not $target) {
  foreach ($e in $edits) { try { if ($e.Current.IsEnabled -and -not $e.Current.IsOffscreen) { $target = $e; break } } catch {} }
}
if (-not $target) { Write-Output "EDIT_NOT_FOUND"; exit 2 }
Write-Output ("edit: id=" + $target.Current.AutomationId + " name=" + $target.Current.Name)

$vp = $target.GetCurrentPattern([System.Windows.Automation.ValuePattern]::Pattern)
$vp.SetValue($Path)
Start-Sleep -Milliseconds 400

# 按钮
$btnCond = New-Object System.Windows.Automation.PropertyCondition($A::ControlTypeProperty, [System.Windows.Automation.ControlType]::Button)
$btns = $dlg.FindAll($TS::Descendants, $btnCond)
$click = $null
foreach ($b in $btns) {
  try {
    $bn = $b.Current.Name; $bid = $b.Current.AutomationId
    if ($ButtonName -ne "") { if ($bn -eq $ButtonName) { $click = $b; break } }
    elseif ($bid -eq "1" -and $bn -like "打开*") { $click = $b; break }
  } catch {}
}
if (-not $click) { foreach ($b in $btns) { Write-Output ("  btn: " + $b.Current.Name + " id=" + $b.Current.AutomationId) }; Write-Output "BTN_NOT_FOUND"; exit 3 }
Write-Output ("click: " + $click.Current.Name + " id=" + $click.Current.AutomationId)
$ip = $click.GetCurrentPattern([System.Windows.Automation.InvokePattern]::Pattern)
$ip.Invoke()
Write-Output "INVOKED"