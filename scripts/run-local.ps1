#!/usr/bin/env pwsh
# Start MySQL, Kafka and the clearing simulator via Docker, then run the four JVMs locally.
param(
    [switch]$SkipInfra
)

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
Push-Location $root
try {
    if (-not $SkipInfra) {
        Write-Host '==> Starting MySQL, Kafka and clearing simulator' -ForegroundColor Cyan
        docker compose up -d mysql kafka external-clearing-simulator
        if ($LASTEXITCODE -ne 0) { throw 'docker compose failed. Is Docker Desktop running?' }
        Write-Host '==> Waiting for Kafka to become healthy (up to 90s)' -ForegroundColor Cyan
        $deadline = (Get-Date).AddSeconds(90)
        do {
            Start-Sleep -Seconds 3
            $state = docker inspect --format '{{.State.Health.Status}}' bfo-kafka 2>$null
        } while ($state -ne 'healthy' -and (Get-Date) -lt $deadline)
        if ($state -ne 'healthy') { Write-Warning 'Kafka is not healthy yet; the services will retry in the background.' }
    }

    $modules = @(
        @{ Name = 'account-service';  Port = 8081; Env = @{ DB_URL = 'jdbc:mysql://localhost:3306/bank_accounts?useSSL=false&allowPublicKeyRetrieval=true&serverTimezone=UTC'; PAYMENT_SERVICE_URL = 'http://localhost:8082' } },
        @{ Name = 'payment-service';  Port = 8082; Env = @{ DB_URL = 'jdbc:mysql://localhost:3306/bank_payments?useSSL=false&allowPublicKeyRetrieval=true&serverTimezone=UTC'; CLEARING_SERVICE_URL = 'http://localhost:8090' } },
        @{ Name = 'api-gateway';      Port = 8080; Env = @{ ACCOUNT_SERVICE_URL = 'http://localhost:8081'; PAYMENT_SERVICE_URL = 'http://localhost:8082' } }
    )

    foreach ($module in $modules) {
        $jar = Get-ChildItem -Path (Join-Path $root "$($module.Name)\target") -Filter '*.jar' -ErrorAction SilentlyContinue |
            Where-Object { $_.Name -notlike '*.original' } | Select-Object -First 1
        if (-not $jar) {
            throw "No jar for $($module.Name). Run scripts/build.ps1 first."
        }
        $envLines = @("`$env:SERVER_PORT='$($module.Port)'", "`$env:JWT_SECRET='bfo-local-dev-jwt-secret-change-me-in-production-0123456789'")
        foreach ($key in $module.Env.Keys) { $envLines += "`$env:$key='$($module.Env[$key])'" }
        $command = ($envLines -join '; ') + "; java -jar `"$($jar.FullName)`""
        Write-Host "==> Starting $($module.Name) on port $($module.Port)" -ForegroundColor Cyan
        Start-Process -FilePath 'powershell' -ArgumentList @('-NoExit', '-Command', $command) -WorkingDirectory $root | Out-Null
    }

    Start-Sleep -Seconds 2
    Write-Host '==> Frontend: cd frontend; npm start (http://localhost:4200)' -ForegroundColor Green
    Write-Host '==> API gateway: http://localhost:8080' -ForegroundColor Green
} finally {
    Pop-Location
}
