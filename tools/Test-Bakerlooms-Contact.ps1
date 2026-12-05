# Read-only check of the live Bakerlooms contact system.
$ErrorActionPreference = "Stop"
Set-Location "C:\Users\Francis\Projects\tea-website"

$devVars = ".dev.vars"
if (-not (Test-Path $devVars)) { throw ".dev.vars not found." }
$key = ([regex]::Match((Get-Content $devVars -Raw), '(?m)^DIAG_KEY="?([^"\r\n]+)"?')).Groups[1].Value
if (-not $key) { throw "DIAG_KEY not found in .dev.vars." }

$url = "https://tea-website.bakerlooms.workers.dev/api/health?key=$key"
Write-Host "Checking the live website..." -ForegroundColor Cyan
try {
  $response = Invoke-WebRequest -Uri $url -UseBasicParsing -TimeoutSec 30
  Write-Host $response.Content
}
catch {
  Write-Host "Request failed: $($_.Exception.Message)" -ForegroundColor Red
}