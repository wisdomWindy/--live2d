param(
  [Parameter(Mandatory=$true)][string]$Path
)
Add-Type @"
using System;
using System.Runtime.InteropServices;
public class Dropper {
  [StructLayout(LayoutKind.Sequential)] struct DROPFILES { public uint pFiles; public int x; public int y; public bool fNC; public bool fWide; }
  [DllImport("kernel32.dll")] static extern IntPtr GlobalAlloc(uint uFlags, UIntPtr dwBytes);
  [DllImport("kernel32.dll")] static extern IntPtr GlobalLock(IntPtr hMem);
  [DllImport("kernel32.dll")] static extern bool GlobalUnlock(IntPtr hMem);
  [DllImport("user32.dll")] static extern bool PostMessage(IntPtr hWnd, uint Msg, IntPtr wParam, IntPtr lParam);
  [DllImport("user32.dll")] static extern bool SetForegroundWindow(IntPtr hWnd);
  public static bool Drop(IntPtr hwnd, string file) {
    byte[] bytes = System.Text.Encoding.Unicode.GetBytes(file + "\0\0");
    int hdrSize = Marshal.SizeOf(typeof(DROPFILES));
    int total = hdrSize + bytes.Length;
    IntPtr hMem = GlobalAlloc(0x0042, (UIntPtr)total); // GHND = GMEM_MOVEABLE|GMEM_ZEROINIT
    if (hMem == IntPtr.Zero) return false;
    IntPtr p = GlobalLock(hMem);
    DROPFILES df = new DROPFILES(); df.pFiles = (uint)hdrSize; df.fNC = false; df.fWide = true;
    Marshal.StructureToPtr(df, p, false);
    Marshal.Copy(bytes, 0, IntPtr.Add(p, hdrSize), bytes.Length);
    GlobalUnlock(hMem);
    SetForegroundWindow(hwnd);
    System.Threading.Thread.Sleep(300);
    return PostMessage(hwnd, 0x0233, hMem, IntPtr.Zero);
  }
}
"@
$p = Get-Process java | Where-Object { $_.Path -match "Cubism" } | Select-Object -First 1
$ok = [Dropper]::Drop($p.MainWindowHandle, $Path)
Write-Output ("drop posted: " + $ok)