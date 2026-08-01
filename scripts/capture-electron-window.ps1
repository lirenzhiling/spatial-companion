param(
    [string]$WindowTitle = 'Spatial Companion',
    [string]$OutputPath = (Join-Path $PSScriptRoot '..\tmp\electron-window.png')
)

Add-Type -AssemblyName System.Drawing

if (-not ('SpatialCompanion.NativeMethods' -as [type])) {
    Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;

namespace SpatialCompanion
{
    public static class NativeMethods
    {
        [StructLayout(LayoutKind.Sequential)]
        public struct Rect
        {
            public int Left;
            public int Top;
            public int Right;
            public int Bottom;
        }

        [DllImport("dwmapi.dll")]
        public static extern int DwmGetWindowAttribute(
            IntPtr windowHandle,
            int attribute,
            out Rect rect,
            int attributeSize
        );

        [DllImport("user32.dll")]
        public static extern bool SetCursorPos(int x, int y);
    }
}
'@
}

$windowProcess = Get-Process electron -ErrorAction SilentlyContinue |
    Where-Object { $_.MainWindowTitle -eq $WindowTitle } |
    Select-Object -First 1

if (-not $windowProcess) {
    throw "Electron window '$WindowTitle' was not found."
}

$windowRect = New-Object SpatialCompanion.NativeMethods+Rect
$extendedFrameBounds = 9
$rectSize = [System.Runtime.InteropServices.Marshal]::SizeOf($windowRect)
$dwmResult = [SpatialCompanion.NativeMethods]::DwmGetWindowAttribute(
        $windowProcess.MainWindowHandle,
        $extendedFrameBounds,
        [ref]$windowRect,
        $rectSize
    )
if ($dwmResult -ne 0) {
    throw "Could not read the Electron window bounds."
}

$width = $windowRect.Right - $windowRect.Left
$height = $windowRect.Bottom - $windowRect.Top

# Reveal the controls that intentionally appear only while the window is hovered.
[void][SpatialCompanion.NativeMethods]::SetCursorPos(
    $windowRect.Left + [Math]::Floor($width / 2),
    $windowRect.Top + 24
)
Start-Sleep -Milliseconds 250

$bitmap = New-Object System.Drawing.Bitmap $width, $height
$graphics = [System.Drawing.Graphics]::FromImage($bitmap)

try {
    $graphics.CopyFromScreen(
        $windowRect.Left,
        $windowRect.Top,
        0,
        0,
        (New-Object System.Drawing.Size $width, $height)
    )

    $resolvedOutputPath = [System.IO.Path]::GetFullPath($OutputPath)
    $outputDirectory = Split-Path -Parent $resolvedOutputPath
    New-Item -ItemType Directory -Path $outputDirectory -Force | Out-Null
    $bitmap.Save($resolvedOutputPath, [System.Drawing.Imaging.ImageFormat]::Png)

    [PSCustomObject]@{
        Path = $resolvedOutputPath
        Width = $width
        Height = $height
        ProcessId = $windowProcess.Id
    }
}
finally {
    $graphics.Dispose()
    $bitmap.Dispose()
}
