param(
  [string]$Tag = 'run',
  [int]$Wait = 22,
  [string]$Extra = '',
  [switch]$Keep,
  [string]$Root = '',
  [string]$Exe = '',
  [string]$Project = '',
  [string]$Map = '/Game/Maps/YuejiRoom',
  [string]$WindowTitle = ''
)
# 参考实现是 YuejiRoom（悦己阅读室）。新项目传入自己的路径：
#   -Project <工程.uproject> -Exe <UnrealEditor.exe> -Root <项目工作目录> -Map /Game/Maps/<Map> -WindowTitle <工程名>
# Root 默认 = 脚本目录的上一级（要求脚本位于 <项目工作目录>\scripts\）。
# 不传 -Project/-Exe 时按本机自动探测（D:\ue\<版本>、C:\Program Files\Epic Games\UE_*、%UE_ROOT%）。
$ErrorActionPreference = 'Stop'
if (-not $Root) { $Root = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path }
if (-not $Project) {
  $cand = 'D:\ue\YuejiRoom\YuejiRoom.uproject'
  if (Test-Path $cand) { $Project = $cand } else { throw '请传 -Project <工程>.uproject（参考默认路径不存在）' }
}
if (-not (Test-Path $Project)) { throw "找不到工程: $Project（请传 -Project）" }
$projDir = Split-Path -Parent (Resolve-Path $Project).Path
if (-not $WindowTitle) { $WindowTitle = [IO.Path]::GetFileNameWithoutExtension($Project) }
if (-not $Exe) {
  $cand = ''
  if ($env:UE_ROOT) {
    $c = Join-Path $env:UE_ROOT 'Engine\Binaries\Win64\UnrealEditor.exe'
    if (Test-Path $c) { $cand = $c }
  }
  if (-not $cand) {
    $found = Get-ChildItem 'D:\ue' -Directory -ErrorAction SilentlyContinue |
      Where-Object { Test-Path (Join-Path $_.FullName 'Engine\Binaries\Win64\UnrealEditor.exe') } |
      Sort-Object Name -Descending | Select-Object -First 1
    if ($found) { $cand = Join-Path $found.FullName 'Engine\Binaries\Win64\UnrealEditor.exe' }
  }
  if (-not $cand) {
    $found = Get-ChildItem 'C:\Program Files\Epic Games' -Directory -ErrorAction SilentlyContinue |
      Where-Object { Test-Path (Join-Path $_.FullName 'Engine\Binaries\Win64\UnrealEditor.exe') } |
      Sort-Object Name -Descending | Select-Object -First 1
    if ($found) { $cand = Join-Path $found.FullName 'Engine\Binaries\Win64\UnrealEditor.exe' }
  }
  if ($cand) { $Exe = $cand } else { throw '找不到 UnrealEditor.exe：请传 -Exe <UnrealEditor.exe>' }
}
if (-not (Test-Path $Exe)) { throw "找不到 UnrealEditor.exe: $Exe（请传 -Exe）" }
$saved = Join-Path $projDir 'Saved'
$log  = Join-Path $Root "logs\game_$Tag.log"
$shot = Join-Path $Root "shots\_$Tag.png"
New-Item -ItemType Directory -Force -Path (Join-Path $Root 'logs'), (Join-Path $Root 'shots') | Out-Null
Get-Process UnrealEditor -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Milliseconds 1500
Remove-Item (Join-Path $saved 'demo_state.txt') -ErrorAction SilentlyContinue
Remove-Item (Join-Path $saved 'autotest.log') -ErrorAction SilentlyContinue
Remove-Item $log -ErrorAction SilentlyContinue
$args_ = @("`"$Project`"", $Map, '-game', '-windowed', '-ResX=1600', '-ResY=900', '-YuejiState', "-abslog=$log", '-ExecCmds=DisableAllScreenMessages')
if ($Extra) { $args_ += $Extra.Split(' ') }
Start-Process $Exe -ArgumentList $args_ | Out-Null

Add-Type @"
using System; using System.Runtime.InteropServices; using System.Text;
public class GWX {
 [DllImport("user32.dll")] public static extern bool EnumWindows(EnumProc cb, IntPtr l); public delegate bool EnumProc(IntPtr h, IntPtr l);
 [DllImport("user32.dll")] public static extern int GetWindowText(IntPtr h, StringBuilder s, int n);
 [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr h);
 [DllImport("user32.dll")] public static extern bool SetWindowPos(IntPtr h, IntPtr after, int x, int y, int cx, int cy, uint flags);
 [DllImport("user32.dll")] public static extern bool GetClientRect(IntPtr h, out RECT r);
 [DllImport("user32.dll")] public static extern bool ClientToScreen(IntPtr h, ref POINT p);
 [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
 public struct RECT { public int L,T,R,B; } public struct POINT { public int X,Y; }
 public static IntPtr Find(string t){ IntPtr r=IntPtr.Zero; EnumWindows((h,l)=>{ if(IsWindowVisible(h)){ var s=new StringBuilder(256); GetWindowText(h,s,256); if(s.ToString().Contains(t)) r=h; } return true; }, IntPtr.Zero); return r; }
}
"@
Add-Type -AssemblyName System.Drawing
$sw = [Diagnostics.Stopwatch]::StartNew()
$h = [IntPtr]::Zero
for ($i = 0; $i -lt 90 -and $h -eq [IntPtr]::Zero; $i++) { Start-Sleep -Milliseconds 1000; $h = [GWX]::Find($WindowTitle) }
"window: $h after $([math]::Round($sw.Elapsed.TotalSeconds))s (title contains '$WindowTitle')"
if ($h -ne [IntPtr]::Zero) {
  [GWX]::SetWindowPos($h, [IntPtr](-1), 0, 0, 0, 0, [uint32](0x1 -bor 0x2 -bor 0x40)) | Out-Null
  Start-Sleep -Seconds $Wait
  New-Item -ItemType Directory -Force -Path (Split-Path $shot) | Out-Null
  $r = New-Object GWX+RECT; [GWX]::GetClientRect($h, [ref]$r) | Out-Null
  $pt = New-Object GWX+POINT; [GWX]::ClientToScreen($h, [ref]$pt) | Out-Null
  $w = $r.R; $ht = $r.B
  $bmp = New-Object System.Drawing.Bitmap $w, $ht
  $g = [System.Drawing.Graphics]::FromImage($bmp)
  $g.CopyFromScreen($pt.X, $pt.Y, 0, 0, $bmp.Size); $g.Dispose()
  $bmp.Save($shot, [System.Drawing.Imaging.ImageFormat]::Png); $bmp.Dispose()
  "captured ${w}x${ht} -> $shot"
}
"--- demo_state ---"
if (Test-Path (Join-Path $saved 'demo_state.txt')) { Get-Content (Join-Path $saved 'demo_state.txt') -Encoding UTF8 } else { '(none)' }
if (Test-Path (Join-Path $saved 'autotest.log')) { '--- autotest ---'; Get-Content (Join-Path $saved 'autotest.log') -Encoding UTF8 }
if (-not $Keep) { Get-Process UnrealEditor -ErrorAction SilentlyContinue | Stop-Process -Force; 'game stopped' }
