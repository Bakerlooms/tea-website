$ErrorActionPreference = "Continue"

$domain = "bakerlooms.com"
$urls = @(
    "https://bakerlooms.com/",
    "https://bakerlooms.com/tea/",
    "https://bakerlooms.com/about/",
    "https://bakerlooms.com/contact/",
    "https://www.bakerlooms.com/",
    "https://tea-website.bakerlooms.workers.dev/"
)

Write-Host ""
Write-Host "Website checks" -ForegroundColor Cyan

$webResults = foreach ($url in $urls) {
    try {
        $response = Invoke-WebRequest `
            -Uri $url `
            -UseBasicParsing `
            -MaximumRedirection 10 `
            -TimeoutSec 30

        [PSCustomObject]@{
            Address = $url
            Status  = $response.StatusCode
            Result  = "Working"
        }
    }
    catch {
        $status = if ($_.Exception.Response) {
            [int]$_.Exception.Response.StatusCode
        }
        else {
            "Unavailable"
        }

        [PSCustomObject]@{
            Address = $url
            Status  = $status
            Result  = "Not working yet"
        }
    }
}

$webResults | Format-Table -AutoSize

Write-Host ""
Write-Host "Nameserver checks" -ForegroundColor Cyan

try {
    Resolve-DnsName $domain -Type NS -DnsOnly |
        Select-Object Name, NameHost, TTL |
        Format-Table -AutoSize
}
catch {
    Write-Host "Nameservers could not be checked." -ForegroundColor Red
}

Write-Host ""
Write-Host "Zoho mail-delivery checks" -ForegroundColor Cyan

try {
    Resolve-DnsName $domain -Type MX -DnsOnly |
        Select-Object Name, NameExchange, Preference, TTL |
        Sort-Object Preference |
        Format-Table -AutoSize
}
catch {
    Write-Host "No MX records were found. Incoming email may not work." -ForegroundColor Red
}

Write-Host ""
Write-Host "SPF and other root TXT records" -ForegroundColor Cyan

try {
    Resolve-DnsName $domain -Type TXT -DnsOnly |
        Select-Object Name, Strings, TTL |
        Format-List
}
catch {
    Write-Host "No root TXT records were found." -ForegroundColor Yellow
}

Write-Host ""
Write-Host "Test finished." -ForegroundColor Green