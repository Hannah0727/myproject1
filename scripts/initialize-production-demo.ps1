[CmdletBinding()]
param(
    [string]$SourceEnv = ".env",
    [string]$TargetEnv = ".env.production-demo"
)

$ErrorActionPreference = "Stop"

function Read-DotEnv([string]$Path) {
    $values = @{}
    if (-not (Test-Path -LiteralPath $Path)) { return $values }
    foreach ($line in Get-Content -LiteralPath $Path) {
        if ($line -match '^\s*([A-Za-z_][A-Za-z0-9_]*)=(.*)$') {
            $values[$matches[1]] = $matches[2]
        }
    }
    return $values
}

function New-Secret([int]$Bytes = 48) {
    $buffer = New-Object byte[] $Bytes
    [System.Security.Cryptography.RandomNumberGenerator]::Fill($buffer)
    return ([Convert]::ToBase64String($buffer)).TrimEnd('=').Replace('+', '-').Replace('/', '_')
}

$target = Read-DotEnv $TargetEnv
$source = Read-DotEnv $SourceEnv
$changed = $false

foreach ($pair in @{ POSTGRES_DB = 'majon'; POSTGRES_USER = 'majon'; DJANGO_ALLOWED_HOSTS = 'test.chillme.party'; DJANGO_CSRF_TRUSTED_ORIGINS = 'https://test.chillme.party' }.GetEnumerator()) {
    if ([string]::IsNullOrWhiteSpace($target[$pair.Key])) { $target[$pair.Key] = $pair.Value; $changed = $true }
}

foreach ($name in @('DJANGO_SECRET_KEY', 'POSTGRES_PASSWORD', 'REDIS_PASSWORD')) {
    if ([string]::IsNullOrWhiteSpace($target[$name])) { $target[$name] = New-Secret; $changed = $true }
}

$copyNames = @('R2_ACCOUNT_ID', 'R2_BUCKET_NAME', 'R2_ACCESS_KEY_ID', 'R2_SECRET_ACCESS_KEY', 'RESEND_API_KEY', 'RESEND_FROM_EMAIL')
foreach ($name in $copyNames) {
    if ([string]::IsNullOrWhiteSpace($target[$name]) -and -not [string]::IsNullOrWhiteSpace($source[$name])) { $target[$name] = $source[$name]; $changed = $true }
}
if ([string]::IsNullOrWhiteSpace($target['CLOUDFLARE_TUNNEL_TOKEN']) -and -not [string]::IsNullOrWhiteSpace($source['claudeflare_tunnels_token'])) {
    $target['CLOUDFLARE_TUNNEL_TOKEN'] = $source['claudeflare_tunnels_token']; $changed = $true
}

$required = @('CLOUDFLARE_TUNNEL_TOKEN', 'R2_ACCOUNT_ID', 'R2_BUCKET_NAME', 'R2_ACCESS_KEY_ID', 'R2_SECRET_ACCESS_KEY') | Where-Object { [string]::IsNullOrWhiteSpace($target[$_]) }
if ($required) { throw "Missing required production settings: $($required -join ', ')" }

if ($changed -or -not (Test-Path -LiteralPath $TargetEnv)) {
    $content = $target.Keys | Sort-Object | ForEach-Object { "$_=$($target[$_])" }
    [System.IO.File]::WriteAllLines((Join-Path (Get-Location) $TargetEnv), $content)
}
Write-Host "Production demo environment file is ready. Secrets were not displayed."
