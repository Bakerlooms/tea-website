param([string]$Summary)
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
function Run-Checked {
    param([string]$Program, [string[]]$Arguments)
    & $Program @Arguments
    if ($LASTEXITCODE -ne 0) { throw "$Program $($Arguments -join ' ') failed with exit code $LASTEXITCODE" }
}
if (-not (Test-Path 'tools/bakerlooms-verify.py')) { throw 'Verification tool missing.' }
Run-Checked 'git' @('diff','--check')
Run-Checked 'git' @('diff','--cached','--check')
$status = @(git status --porcelain --untracked-files=all)
if ($LASTEXITCODE -ne 0) { throw 'Git status failed.' }
if ($status.Count -gt 0) {
    if ([string]::IsNullOrWhiteSpace($Summary)) { $Summary = Read-Host 'Describe the website changes' }
    if ([string]::IsNullOrWhiteSpace($Summary)) { throw 'A summary is required.' }
    $Summary = ($Summary -replace '[\r\n]+',' ').Trim()
    $blocked = @($status | Where-Object { $_ -match '(?i)(^|[ /\\])(?:\.env(?:\.|$)|\.dev\.vars(?:\.|$)|[^/\\]*\.(?:pem|key|pfx|p12|sqlite|db)$)' -and $_ -notmatch '(?i)\.example$' })
    if ($blocked.Count -gt 0) { throw 'Potential secret or database file in Git changes. Publication stopped.' }
    $date = Get-Date -Format 'yyyy-MM-dd HH:mm'
    $note = "`r`n### $date - Publication candidate`r`n`r`n- $Summary`r`n- Build, local preview and live checks required by guarded publisher.`r`n- The publication outcome is recorded in the console, not assumed here.`r`n"
    [IO.File]::AppendAllText((Join-Path $PSScriptRoot 'AI_WEBSITE_CONTEXT.md'),$note,(New-Object Text.UTF8Encoding($false)))
}
Write-Host "`n===== BUILD =====" -ForegroundColor Cyan
Run-Checked 'git' @('diff','--check')
Run-Checked 'python' @('-X','utf8','tools/bakerlooms-security-gate.py','pre')
Run-Checked 'npm.cmd' @('run','build')
if (-not (Test-Path 'dist/server/wrangler.json')) { throw 'Generated Worker configuration missing.' }
if (-not (Test-Path 'dist/client/index.html')) { throw 'Generated homepage missing.' }
Write-Host "`n===== LOCAL WORKER VERIFICATION =====" -ForegroundColor Cyan
Run-Checked 'python' @('-X','utf8','tools/bakerlooms-verify.py','local')
Run-Checked 'python' @('-X','utf8','tools/bakerlooms-preview-cleanup.py')
Run-Checked 'python' @('-X','utf8','tools/bakerlooms-security-gate.py','post')
Run-Checked 'python' @('-X','utf8','tools/bakerlooms-production-config.py')
if ($status.Count -gt 0) {
    Write-Host "`n===== GIT BACKUP =====" -ForegroundColor Cyan
    Run-Checked 'git' @('add','-A')
    Run-Checked 'git' @('diff','--cached','--check')
    Run-Checked 'git' @('commit','-m',('Publish: '+$Summary))
}
Run-Checked 'git' @('push')
Write-Host "`n===== CLOUDFLARE DEPLOYMENT =====" -ForegroundColor Cyan
Run-Checked 'npx.cmd' @('--no-install','wrangler','deploy')
Write-Host "`n===== LIVE VERIFICATION =====" -ForegroundColor Cyan
Run-Checked 'python' @('-X','utf8','tools/bakerlooms-verify.py','live')
& python -X utf8 tools/bakerlooms-indexnow.py
$indexNowExit = $LASTEXITCODE
Write-Host 'BUILD, LOCAL AND LIVE HTTP TESTS PASSED.' -ForegroundColor Green
Write-Host 'Review database and email verification results above. Inbox delivery is not automatically proven.'

if ($indexNowExit -ne 0) { Write-Warning "Deployment verified; discovery notification pending. See private IndexNow report."; exit 2 }
