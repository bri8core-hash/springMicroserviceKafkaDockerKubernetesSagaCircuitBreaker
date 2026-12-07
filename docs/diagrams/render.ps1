#!/usr/bin/env pwsh
# Render the SVG diagram sources to PNG with headless Chrome (2x for print quality).
param(
    [string]$Chrome = 'C:\Program Files\Google\Chrome\Application\chrome.exe'
)

$ErrorActionPreference = 'Stop'
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$profile = Join-Path $env:TEMP ('bfo-diagram-chrome-' + [guid]::NewGuid().ToString('N'))
Add-Type -AssemblyName System.Drawing

$sizes = [ordered]@{
    'architecture'    = @(1580, 1000)
    'components'      = @(1720, 1090)
    'saga-sequence'   = @(1700, 1380)
    'transfer-states' = @(1500, 640)
    'deployment'      = @(1660, 940)
}

foreach ($name in $sizes.Keys) {
    $w = $sizes[$name][0]
    $h = $sizes[$name][1]
    $html = Join-Path $here "$name.html"
    $png = Join-Path $here "$name.png"
    if (-not (Test-Path $html)) { throw "missing $html - run generate_diagrams.py first" }

    $previous = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'   # Chrome reports progress on stderr
    & $Chrome --headless=new --disable-gpu --hide-scrollbars --no-first-run `
        --user-data-dir="$profile" --force-device-scale-factor=2 `
        --window-size="$w,$h" --screenshot="$png" ("file:///" + $html.Replace('\', '/')) 2>&1 | Out-Null
    $ErrorActionPreference = $previous
    if (-not (Test-Path $png)) { throw "failed to render $name" }

    $img = [System.Drawing.Image]::FromFile($png)
    Write-Host ("{0}: {1}x{2} px, {3} KB" -f $name, $img.Width, $img.Height,
        [math]::Round((Get-Item $png).Length / 1KB))
    $img.Dispose()
}

Remove-Item -Recurse -Force $profile -ErrorAction SilentlyContinue
