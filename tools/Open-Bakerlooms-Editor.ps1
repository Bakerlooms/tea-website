$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $PSScriptRoot
$editorUrl = "http://127.0.0.1:4321/keystatic"

Set-Location $projectRoot

$serverRunning = Get-NetTCPConnection `
  -LocalPort 4321 `
  -State Listen `
  -ErrorAction SilentlyContinue

if (-not $serverRunning) {
  $safePath = $projectRoot.Replace("'", "''")

  Start-Process powershell.exe -ArgumentList `
    "-NoExit", `
    "-ExecutionPolicy", `
    "Bypass", `
    "-Command", `
    "`$Host.UI.RawUI.WindowTitle='Bakerlooms Website Editor Server'; Set-Location '$safePath'; npm run dev -- --host 127.0.0.1 --port 4321"

  $ready = $false

  for ($attempt = 1; $attempt -le 30; $attempt++) {
    Start-Sleep -Seconds 2

    try {
      $response = Invoke-WebRequest `
        -Uri $editorUrl `
        -UseBasicParsing `
        -TimeoutSec 3

      if ($response.StatusCode -eq 200) {
        $ready = $true
        break
      }
    }
    catch {
      # The server may still be starting.
    }
  }

  if (-not $ready) {
    throw "The Bakerlooms editor did not start within 60 seconds. Check the server PowerShell window for an error."
  }
}

Start-Process $editorUrl