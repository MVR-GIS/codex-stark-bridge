[CmdletBinding()]
param(
    [string]$EnvKeyName = "GENAI_API_KEY",
    [switch]$ForceConfig
)

$ErrorActionPreference = "Stop"

# 1. Verify an active Conda / Miniforge environment
if (-not $env:CONDA_PREFIX) {
    throw "No active Conda environment detected. Activate your Miniforge or arcgispro-py3-clone environment first."
}

$pyExe = Join-Path $env:CONDA_PREFIX "python.exe"
$scriptsDir = Join-Path $env:CONDA_PREFIX "Scripts"

Write-Host "==> Installing/upgrading openai-codex-cli-bin in $env:CONDA_PREFIX..." -ForegroundColor Cyan
& $pyExe -m pip install --upgrade openai-codex-cli-bin

# 2. Copy precompiled codex.exe into Conda Scripts\ so it shadows any legacy npm shim
$binCodex = Join-Path $env:CONDA_PREFIX "Lib\site-packages\codex_cli_bin\bin\codex.exe"
$targetCodex = Join-Path $scriptsDir "codex.exe"

if (-not (Test-Path $binCodex)) {
    throw "Could not locate codex.exe at $binCodex after pip install."
}
Copy-Item -Path $binCodex -Destination $targetCodex -Force
Write-Host "==> Installed $(& $targetCodex --version) to $targetCodex" -ForegroundColor Green

# 3. Deploy stark_bridge.py to %USERPROFILE%\.codex\
$codexHome = Join-Path $env:USERPROFILE ".codex"
if (-not (Test-Path $codexHome)) {
    New-Item -Path $codexHome -ItemType Directory -Force | Out-Null
}

$repoRoot = $PSScriptRoot
Copy-Item -Path (Join-Path $repoRoot "stark_bridge.py") -Destination (Join-Path $codexHome "stark_bridge.py") -Force
Write-Host "==> Deployed stark_bridge.py to $codexHome\stark_bridge.py" -ForegroundColor Green

# 4. Install config.toml from config.example.toml (preserving existing config unless -ForceConfig)
$userConfig = Join-Path $codexHome "config.toml"
$exampleConfig = Join-Path $repoRoot "config.example.toml"

if (-not (Test-Path $userConfig) -or $ForceConfig) {
    if (Test-Path $userConfig) {
        $backup = "$userConfig.bak.$(Get-Date -Format 'yyyyMMdd-HHmmss')"
        Copy-Item -Path $userConfig -Destination $backup -Force
        Write-Host "==> Backed up existing config.toml to $backup" -ForegroundColor Yellow
    }
    (Get-Content $exampleConfig) -replace 'env_key = "GENAI_API_KEY"', "env_key = `"$EnvKeyName`"" |
        Set-Content -Path $userConfig -Encoding UTF8
    Write-Host "==> Wrote $userConfig (env_key = $EnvKeyName)" -ForegroundColor Green
} else {
    Write-Host "==> Existing $userConfig preserved (pass -ForceConfig to overwrite)." -ForegroundColor Yellow
}

# 5. Check API key environment variable
$keyVal = [Environment]::GetEnvironmentVariable($EnvKeyName, "Process")
if (-not $keyVal) {
    $keyVal = [Environment]::GetEnvironmentVariable($EnvKeyName, "User")
}

if ($keyVal) {
    Write-Host "==> Verified environment variable '$EnvKeyName' is set." -ForegroundColor Green
} else {
    Write-Warning "Environment variable '$EnvKeyName' is not set. Add your STARK API key under Windows User Environment Variables and restart your terminal."
}

Write-Host "`nSetup complete. Start the bridge with '.\start-bridge.ps1' (or 'python -u $codexHome\stark_bridge.py') and run 'codex'." -ForegroundColor Cyan
