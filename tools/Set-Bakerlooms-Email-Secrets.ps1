# Sets the production email secrets for the Bakerlooms Worker.
# Run this after creating an application-specific password in Zoho Mail.
$ErrorActionPreference = "Stop"
Set-Location "C:\Users\Francis\Projects\tea-website"

Write-Host "Bakerlooms email secrets" -ForegroundColor Cyan
Write-Host "Use an application-specific password from Zoho Mail, not your login password." -ForegroundColor Yellow

$secure = Read-Host "Zoho SMTP password for quality@bakerlooms.com" -AsSecureString
$plain = [System.Net.NetworkCredential]::new("", $secure).Password
if (-not $plain) { throw "No password entered. Nothing was changed." }

$tmp = Join-Path $env:TEMP ("bl-smtp-" + (Get-Date -Format "yyyyMMddHHmmss") + ".txt")
try {
  [System.IO.File]::WriteAllText($tmp, $plain, (New-Object System.Text.UTF8Encoding $false))
  cmd /d /s /c "npx wrangler secret put SMTP_PASSWORD < `"$tmp`""
  if ($LASTEXITCODE -ne 0) { throw "Wrangler could not store the secret." }
}
finally {
  if (Test-Path $tmp) { Remove-Item $tmp -Force -ErrorAction SilentlyContinue }
  $plain = $null
}

Write-Host ""
Write-Host "Saved. The website will now email contact messages to quality@bakerlooms.com." -ForegroundColor Green
Write-Host "Check it with: powershell -File tools\Test-Bakerlooms-Contact.ps1" -ForegroundColor Green