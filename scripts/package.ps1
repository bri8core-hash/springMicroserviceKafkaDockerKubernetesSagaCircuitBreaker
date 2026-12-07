#!/usr/bin/env pwsh
# Produce a clean distributable zip, excluding build output and dependencies.
param(
    [string]$Output = ''
)

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
if (-not $Output) {
    $Output = Join-Path (Split-Path -Parent $root) 'bank-frontoffice-mvp.zip'
}

# Build the tree inside a folder named bank-frontoffice-mvp so the zip has one clean root folder.
$stageRoot = Join-Path $env:TEMP ('bfo-zip-' + [guid]::NewGuid().ToString('N'))
$stage = Join-Path $stageRoot 'bank-frontoffice-mvp'
New-Item -ItemType Directory -Path $stage -Force | Out-Null

Write-Host "==> Staging clean copy in $stage" -ForegroundColor Cyan
$excludeDirs = @('target', 'node_modules', '.angular', 'dist', 'coverage', 'logs', '.git', '.idea', '.vscode')
$robocopyArgs = @($root, $stage, '/MIR', '/NFL', '/NDL', '/NJH', '/NJS', '/NP')
foreach ($dir in $excludeDirs) { $robocopyArgs += @('/XD', $dir) }
$robocopyArgs += @('/XF', '*.zip', '*.log')

& robocopy @robocopyArgs | Out-Null
if ($LASTEXITCODE -ge 8) { throw "robocopy failed with exit code $LASTEXITCODE" }

if (Test-Path $Output) { Remove-Item $Output -Force }
Write-Host "==> Compressing to $Output" -ForegroundColor Cyan
Compress-Archive -Path $stage -DestinationPath $Output -CompressionLevel Optimal

Remove-Item -Recurse -Force $stageRoot
$size = [math]::Round((Get-Item $Output).Length / 1MB, 2)
Write-Host "==> Created $Output ($size MB)" -ForegroundColor Green
