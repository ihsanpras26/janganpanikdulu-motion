param(
    [string]$BlendFile = ""
)

$ErrorActionPreference = "Stop"

function Resolve-BlenderExe {
    $candidates = @()
    if ($env:BLENDER_EXE) { $candidates += $env:BLENDER_EXE }
    $candidates += "D:\Tools\blender-4.2.16-windows-x64\blender.exe"
    $candidates += "C:\Program Files\Blender Foundation\Blender 4.2\blender.exe"

    $pfDirs = Get-ChildItem "C:\Program Files\Blender Foundation" -Directory -Filter "Blender*" -ErrorAction SilentlyContinue |
        Sort-Object Name -Descending
    foreach ($d in $pfDirs) {
        $candidates += (Join-Path $d.FullName "blender.exe")
    }

    foreach ($c in $candidates) {
        if ($c -and (Test-Path $c)) { return $c }
    }

    $cmd = Get-Command blender -ErrorAction SilentlyContinue
    if ($cmd) { return $cmd.Source }

    throw "blender.exe tidak ditemukan. Install Blender 4.2 LTS atau set `$env:BLENDER_EXE."
}

$BlenderExe = Resolve-BlenderExe
$AutoStartPy = Join-Path $PSScriptRoot "tools\autostart_mcp.py"
$DefaultBlend = Join-Path $PSScriptRoot "output\demo_pbr_cutaway.blend"

$argsList = @()
if ($BlendFile -and (Test-Path $BlendFile)) {
    $argsList += (Resolve-Path $BlendFile).Path
} elseif (-not $BlendFile -and (Test-Path $DefaultBlend)) {
    $argsList += $DefaultBlend
}
$argsList += @("--python", $AutoStartPy)

Write-Host "[JPD] Membuka $BlenderExe dengan MCP Server auto-start (port 9876)..." -ForegroundColor Cyan
Start-Process -FilePath $BlenderExe -ArgumentList $argsList
