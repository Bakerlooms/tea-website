param(
  [string]$Summary
)

$ErrorActionPreference = "Stop"
$projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $projectRoot

$utf8 = New-Object System.Text.UTF8Encoding($false)
$contextPath = Join-Path $projectRoot "AI_WEBSITE_CONTEXT.md"

if (-not (Test-Path ".git")) {
  throw "This folder is not connected to Git."
}

$statusLines = @(
  git status --short |
    Where-Object { $_ -and $_.Trim().Length -gt 0 }
)

if ($LASTEXITCODE -ne 0) {
  throw "Git could not check the website files."
}

$hasChanges = $statusLines.Count -gt 0

if ($hasChanges) {
  if ([string]::IsNullOrWhiteSpace($Summary)) {
    $Summary = Read-Host "Briefly describe what you changed"
  }

  if ([string]::IsNullOrWhiteSpace($Summary)) {
    throw "A short description is required so the AI project record stays accurate."
  }

  $Summary = ($Summary -replace "\s+", " ").Trim()

  $changedFiles = @(
    $statusLines | ForEach-Object {
      if ($_.Length -ge 4) {
        $_.Substring(3).Trim()
      }
    }
  )

  $blockedFiles = @(
    $changedFiles | Where-Object {
      $_ -match '(^|[\\/])(\.env($|\.)|\.dev\.vars$)|\.(pem|key)$'
    }
  )

  if ($blockedFiles.Count -gt 0) {
    throw "Publishing stopped because a possible secret file was detected: $($blockedFiles -join ', ')"
  }

  $originalContext = [System.IO.File]::ReadAllText($contextPath)

  try {
    $date = Get-Date -Format "d MMMM yyyy"
    $context = $originalContext

    $context = [regex]::Replace(
      $context,
      '(?m)^Last updated:.*$',
      "Last updated: $date"
    )

    $recordedFiles = @(
      $changedFiles
      "AI_WEBSITE_CONTEXT.md"
    ) | Sort-Object -Unique

    $fileList = (
      $recordedFiles |
        ForEach-Object { "- $_" }
    ) -join [Environment]::NewLine

    $entry = @"

### ${date}: Published website update

- Summary: $Summary
- Files included in this update:
$fileList
- Validation: npm run build passed before publication.
- Source backup: committed and pushed to the private GitHub repository.
- Deployment target: Cloudflare Worker tea-website.
"@

    $context += $entry
    [System.IO.File]::WriteAllText($contextPath, $context, $utf8)

    Write-Host ""
    Write-Host "Checking the website before publishing..." -ForegroundColor Cyan

    npm run build

    if ($LASTEXITCODE -ne 0) {
      throw "The website build failed."
    }
  }
  catch {
    [System.IO.File]::WriteAllText(
      $contextPath,
      $originalContext,
      $utf8
    )

    throw
  }

  git add -A

  $commitMessage = "Publish: $Summary"

  if ($commitMessage.Length -gt 72) {
    $commitMessage = $commitMessage.Substring(0, 72).TrimEnd()
  }

  git commit -m $commitMessage

  if ($LASTEXITCODE -ne 0) {
    throw "Git could not save the website update."
  }

  git push

  if ($LASTEXITCODE -ne 0) {
    throw "GitHub upload failed. The changes are still saved locally."
  }
}
else {
  Write-Host ""
  Write-Host "No unpublished file changes were found." -ForegroundColor Yellow
  Write-Host "Checking and redeploying the current version..." -ForegroundColor Yellow

  npm run build

  if ($LASTEXITCODE -ne 0) {
    throw "The website build failed."
  }
}

Write-Host ""
Write-Host "Deploying to Cloudflare..." -ForegroundColor Cyan

npx wrangler deploy

if ($LASTEXITCODE -ne 0) {
  throw "Cloudflare deployment failed. Your work is still safely stored in GitHub."
}

Write-Host ""
Write-Host "Publication completed successfully." -ForegroundColor Green
Write-Host "Live website: https://tea-website.bakerlooms.workers.dev" -ForegroundColor Green