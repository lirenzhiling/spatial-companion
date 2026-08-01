param(
    [string]$OutputPath = (Join-Path $PSScriptRoot '..\tmp\screen.png')
)

if (-not ('SpatialCompanion.DpiNativeMethods' -as [type])) {
    Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;

namespace SpatialCompanion
{
    public static class DpiNativeMethods
    {
        [DllImport("user32.dll")]
        public static extern bool SetProcessDpiAwarenessContext(
            IntPtr dpiContext
        );
    }
}
'@
}

# Per-monitor v2 awareness keeps Windows display scaling from cropping captures.
[void][SpatialCompanion.DpiNativeMethods]::SetProcessDpiAwarenessContext(
    [IntPtr](-4)
)

Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing

$screenBounds = [System.Windows.Forms.SystemInformation]::VirtualScreen
$bitmap = New-Object System.Drawing.Bitmap (
    $screenBounds.Width,
    $screenBounds.Height
)
$graphics = [System.Drawing.Graphics]::FromImage($bitmap)

try {
    $graphics.CopyFromScreen(
        $screenBounds.Left,
        $screenBounds.Top,
        0,
        0,
        $screenBounds.Size
    )

    $resolvedOutputPath = [System.IO.Path]::GetFullPath($OutputPath)
    $outputDirectory = Split-Path -Parent $resolvedOutputPath
    New-Item -ItemType Directory -Path $outputDirectory -Force | Out-Null
    $bitmap.Save($resolvedOutputPath, [System.Drawing.Imaging.ImageFormat]::Png)

    [PSCustomObject]@{
        Path = $resolvedOutputPath
        Width = $screenBounds.Width
        Height = $screenBounds.Height
    }
}
finally {
    $graphics.Dispose()
    $bitmap.Dispose()
}

