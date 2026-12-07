#!/usr/bin/env pwsh
# End-to-end smoke test through the API gateway: login, list accounts, initiate a transfer,
# then read the SAGA state and the payment participant view.
param(
    [string]$Gateway = 'http://localhost:8080',
    [string]$Username = 'teller1',
    [string]$Password = 'Teller@123',
    [string]$SourceAccount = '1000000001',
    [string]$TargetAccount = '1000000002',
    [string]$TargetBank = 'BANK001',
    [decimal]$Amount = 125.00
)

$ErrorActionPreference = 'Stop'

function Write-Step($text) { Write-Host "`n==> $text" -ForegroundColor Cyan }

Write-Step "Logging in as $Username"
$loginBody = @{ username = $Username; password = $Password } | ConvertTo-Json
$login = Invoke-RestMethod -Method Post -Uri "$Gateway/api/auth/login" -ContentType 'application/json' -Body $loginBody
$headers = @{ Authorization = "Bearer $($login.accessToken)" }
Write-Host "Authenticated as $($login.fullName) with roles $($login.roles -join ', ')" -ForegroundColor Green

Write-Step 'Reading accounts'
$accounts = Invoke-RestMethod -Method Get -Uri "$Gateway/api/accounts?page=0&size=5" -Headers $headers
Write-Host "Accounts on page: $($accounts.totalElements)"
$accounts.content | Format-Table accountNumber, customerName, balance, status -AutoSize | Out-String | Write-Host

Write-Step "Initiating transfer $Amount from $SourceAccount to $TargetAccount"
$idempotencyKey = [guid]::NewGuid().ToString()
$transferBody = @{
    sourceAccountNumber = $SourceAccount
    targetAccountNumber = $TargetAccount
    targetBankCode      = $TargetBank
    beneficiaryName     = 'Smoke Test Beneficiary'
    amount              = $Amount
    currency            = 'INR'
    description         = 'Smoke test transfer'
} | ConvertTo-Json
$transfer = Invoke-RestMethod -Method Post -Uri "$Gateway/api/transfers" -Headers ($headers + @{ 'Idempotency-Key' = $idempotencyKey }) -ContentType 'application/json' -Body $transferBody
Write-Host "Transfer $($transfer.reference) created with status $($transfer.status)" -ForegroundColor Green

Write-Step 'Waiting 5s for Kafka choreography and clearing'
Start-Sleep -Seconds 5

$latest = Invoke-RestMethod -Method Get -Uri "$Gateway/api/transfers/$($transfer.id)" -Headers $headers
Write-Host "Transfer status: $($latest.status) (external ref: $($latest.externalReference))"

$payment = Invoke-RestMethod -Method Get -Uri "$Gateway/api/transfers/$($transfer.id)/payment" -Headers $headers
if ($payment.available -and $payment.payment) {
    Write-Host "Payment status: $($payment.payment.status), attempts: $($payment.payment.attempts)" -ForegroundColor Green
} else {
    Write-Host "Payment lookup: $($payment.message)" -ForegroundColor Yellow
}

Write-Step 'Payment statistics'
Invoke-RestMethod -Method Get -Uri "$Gateway/api/payments/stats" -Headers $headers | Format-List

Write-Host "`nSmoke test finished. Open the frontend and sign in as $Username." -ForegroundColor Green
