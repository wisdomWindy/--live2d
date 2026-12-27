Add-Type -AssemblyName System.Windows.Forms, System.Drawing
Add-Type @"
using System;
using System.Runtime.InteropServices;
public class Win32Op {
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr hWnd);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr hWnd, int nCmdShow);
  [DllImport("user32.dll")] public static extern bool MoveWindow(IntPtr hWnd, int X, int Y, int nWidth, int nHeight, bool bRepaint);
  [DllImport("user32.dll")] public static extern bool SetCursorPos(int X, int Y);
  [DllImport("user32.dll")] public static extern void mouse_event(uint f, uint dx, uint dy, uint d, UIntPtr e);
  [DllImport("user32.dll")] public static extern void keybd_event(byte vk, byte scan, uint flags, UIntPtr extra);
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr hWnd, out RECT rect);
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr hWnd, out uint pid);
  [DllImport("user32.dll")] public static extern bool BringWindowToTop(IntPtr hWnd);
  [DllImport("user32.dll")] public static extern bool SwitchToThisWindow(IntPtr hWnd, bool fAltTab);
  [DllImport("user32.dll")] public static extern bool AttachThreadInput(uint idAttach, uint idAttachTo, bool fAttach);
  [DllImport("user32.dll")] public static extern IntPtr GetWindow(IntPtr hWnd, uint uCmd);
  [StructLayout(LayoutKind.Sequential)] public struct RECT { public int Left, Top, Right, Bottom; }
  public static void Click(int x, int y) {
    SetCursorPos(x, y);
    System.Threading.Thread.Sleep(180);
    mouse_event(2, 0, 0, 0, UIntPtr.Zero);
    System.Threading.Thread.Sleep(70);
    mouse_event(4, 0, 0, 0, UIntPtr.Zero);
  }
  public static void DoubleClick(int x, int y) {
    SetCursorPos(x, y);
    System.Threading.Thread.Sleep(180);
    mouse_event(2, 0, 0, 0, UIntPtr.Zero); mouse_event(4, 0, 0, 0, UIntPtr.Zero);
    System.Threading.Thread.Sleep(80);
    mouse_event(2, 0, 0, 0, UIntPtr.Zero); mouse_event(4, 0, 0, 0, UIntPtr.Zero);
  }
  public static void RightClick(int x, int y) {
    SetCursorPos(x, y);
    System.Threading.Thread.Sleep(180);
    mouse_event(8, 0, 0, 0, UIntPtr.Zero); mouse_event(16, 0, 0, 0, UIntPtr.Zero);
  }
  public static void Key(byte vk) { keybd_event(vk, 0, 0, UIntPtr.Zero); keybd_event(vk, 0, 2, UIntPtr.Zero); }
  public static IntPtr ForceForeground(IntPtr hWnd) {
    // ALT 轻敲解锁前台锁，再切到目标窗口
    keybd_event(0x12, 0, 0, UIntPtr.Zero);
    keybd_event(0x12, 0, 2, UIntPtr.Zero);
    ShowWindow(hWnd, 9);
    SwitchToThisWindow(hWnd, true);
    BringWindowToTop(hWnd);
    SetForegroundWindow(hWnd);
    System.Threading.Thread.Sleep(350);
    if (GetForegroundWindow() != hWnd) {
      IntPtr fg = GetForegroundWindow();
      uint fgPid, tgPid;
      uint fgTid = GetWindowThreadProcessId(fg, out fgPid);
      uint tgTid = GetWindowThreadProcessId(hWnd, out tgPid);
      AttachThreadInput(fgTid, tgTid, true);
      SetForegroundWindow(hWnd);
      BringWindowToTop(hWnd);
      AttachThreadInput(fgTid, tgTid, false);
    }
    return GetForegroundWindow();
  }
}
"@

function Get-CubismProc {
  Get-Process | Where-Object { $_.Name -eq "java" -and $_.Path -match "Cubism" } | Select-Object -First 1
}

function Focus-Cubism {
  param([int]$Width = 1600, [int]$Height = 1000, [int]$X = 0, [int]$Y = 0)
  $p = Get-CubismProc
  if (-not $p) { throw "Cubism Editor 未运行" }
  $h = $p.MainWindowHandle
  $fg = [Win32Op]::ForceForeground($h)
  if ($fg -ne $h) {
    Start-Sleep -Milliseconds 500
    $fg = [Win32Op]::ForceForeground($h)
  }
  [Win32Op]::MoveWindow($h, $X, $Y, $Width, $Height, $true) | Out-Null
  Start-Sleep -Milliseconds 500
  return $h
}

# 前台窗口是否属于 Cubism（主窗或其对话框）
function Test-CubismForeground {
  $p = Get-CubismProc
  if (-not $p) { return $false }
  $fg = [Win32Op]::GetForegroundWindow()
  [uint32]$fgPid = 0
  [void][Win32Op]::GetWindowThreadProcessId($fg, [ref]$fgPid)
  return ($fgPid -eq $p.Id)
}

function Save-Screenshot {
  param([string]$Path)
  $b = [System.Windows.Forms.SystemInformation]::VirtualScreen
  $bmp = New-Object System.Drawing.Bitmap $b.Width, $b.Height
  $g = [System.Drawing.Graphics]::FromImage($bmp)
  $g.CopyFromScreen($b.Left, $b.Top, 0, 0, $bmp.Size)
  $bmp.Save($Path, [System.Drawing.Imaging.ImageFormat]::Png)
  $g.Dispose(); $bmp.Dispose()
}