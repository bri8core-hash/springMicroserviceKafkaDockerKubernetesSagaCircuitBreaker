#!/usr/bin/env pwsh
# Build every backend module and the Angular frontend.
param(
    [switch]$SkipTests,
    [switch]$SkipFrontend
)

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
Push-Location $root
try {
    Write-Host "==> Building Java reactor in $root" -ForegroundColor Cyan
    if ($SkipTests) {
        mvn -B clean package -DskipTests
    } else {
        mvn -B clean verify
    }
    if ($LASTEXITCODE -ne 0) { throw "Maven build failed with exit code $LASTEXITCODE" }

    if (-not $SkipFrontend) {
        Write-Host '==> Installing frontend dependencies' -ForegroundColor Cyan
        Push-Location (Join-Path $root 'frontend')
        try {
            npm ci
            if ($LASTEXITCODE -ne 0) { throw "npm ci failed with exit code $LASTEXITCODE" }
            npm run build
            if ($LASTEXITCODE -ne 0) { throw "Angular build failed with exit code $LASTEXITCODE" }
        } finally {
            Pop-Location
        }
    }
    Write-Host '==> Build complete' -ForegroundColor Green
} finally {
    Pop-Location
}
