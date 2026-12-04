[CmdletBinding()]
param(
    [string]$EnvKeyName = "GENAI_API_KEY",
    [switch]$ForceConfig,
    [switch]$SkipExtension,
    [switch]$SkipCli,
    [switch]$StartBridge
)

$ErrorActionPreference = "Stop"

# 1. Verify an active Conda / Miniforge environment
if (-not $env:CONDA_PREFIX) {
    throw "No active Conda environment detected. Activate your Miniforge or arcgispro-py3-clone environment first."
}

$pyExe = Join-Path $env:CONDA_PREFIX "python.exe"
$scriptsDir = Join-Path $env:CONDA_PREFIX "Scripts"
$repoRoot = $PSScriptRoot

# 2. Deploy stark_bridge.py and stark_models.json to %USERPROFILE%\.codex\
$codexHome = Join-Path $env:USERPROFILE ".codex"
if (-not (Test-Path $codexHome)) {
    New-Item -Path $codexHome -ItemType Directory -Force | Out-Null
}

Copy-Item -Path (Join-Path $repoRoot "stark_bridge.py") -Destination (Join-Path $codexHome "stark_bridge.py") -Force
Write-Host "==> Deployed stark_bridge.py to $codexHome\stark_bridge.py" -ForegroundColor Green

$userModelsPath = Join-Path $codexHome "stark_models.json"
Copy-Item -Path (Join-Path $repoRoot "stark_models.json") -Destination $userModelsPath -Force
Write-Host "==> Deployed stark_models.json to $userModelsPath" -ForegroundColor Green

# 3. Install config.toml from config.example.toml (preserving existing config unless -ForceConfig)
$userConfig = Join-Path $codexHome "config.toml"
$exampleConfig = Join-Path $repoRoot "config.example.toml"

if (-not (Test-Path $userConfig) -or $ForceConfig) {
    if (Test-Path $userConfig) {
        $backup = "$userConfig.bak.$(Get-Date -Format 'yyyyMMdd-HHmmss')"
        Copy-Item -Path $userConfig -Destination $backup -Force
        Write-Host "==> Backed up existing config.toml to $backup" -ForegroundColor Yellow
    }
    $content = (Get-Content $exampleConfig) `
        -replace 'env_key = "GENAI_API_KEY"', "env_key = `"$EnvKeyName`"" `
        -replace '__STARK_MODELS_PATH__', $userModelsPath
    Set-Content -Path $userConfig -Value $content -Encoding UTF8
    Write-Host "==> Wrote $userConfig (env_key = $EnvKeyName, model_catalog_json = $userModelsPath)" -ForegroundColor Green
} else {
    Write-Host "==> Existing $userConfig preserved (pass -ForceConfig to overwrite)." -ForegroundColor Yellow
    $existingText = Get-Content -Path $userConfig -Raw
    if ($existingText -notmatch 'model_catalog_json\s*=') {
        Write-Warning "Existing $userConfig does not define 'model_catalog_json'. Add: model_catalog_json = '$userModelsPath' or re-run with -ForceConfig."
    }
}

# 4. Install the Codex VS Code extension (openai.chatgpt + openai.codex-audio) in Positron via P3M + Windows Schannel
if (-not $SkipExtension) {
    $positronCandidates = @(
        (Join-Path $env:LOCALAPPDATA "Programs\Positron\bin\positron.cmd"),
        "C:\Program Files\Positron\bin\positron.cmd"
    )
    $positronCmd = $positronCandidates | Where-Object { Test-Path $_ } | Select-Object -First 1
    if (-not $positronCmd) {
        $cmdObj = Get-Command "positron.cmd" -ErrorAction SilentlyContinue
        if ($cmdObj) { $positronCmd = $cmdObj.Source }
    }

    if (-not $positronCmd) {
        Write-Warning "Positron CLI (positron.cmd) not found. Skipping Codex GUI extension install."
    } else {
        Write-Host "==> Resolving openai.chatgpt & openai.codex-audio VSIX packages from P3M..." -ForegroundColor Cyan
        $resolverScript = Join-Path $repoRoot "resolve_extension_vsix.py"
        $audioMeta = (& $pyExe $resolverScript "openai.codex-audio" "universal") | ConvertFrom-Json
        $chatgptMeta = (& $pyExe $resolverScript "openai.chatgpt" "win32-x64") | ConvertFrom-Json

        $tmpDir = Join-Path $env:TEMP "codex-stark-vsix-$([guid]::NewGuid().ToString('N').Substring(0,8))"
        New-Item -Path $tmpDir -ItemType Directory -Force | Out-Null

        try {
            [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
            $wc = New-Object System.Net.WebClient

            $audioVsix = Join-Path $tmpDir "openai.codex-audio-$($audioMeta.version).vsix"
            $chatgptVsix = Join-Path $tmpDir "openai.chatgpt-$($chatgptMeta.version)@win32-x64.vsix"

            Write-Host "==> Downloading openai.codex-audio v$($audioMeta.version) via Windows Schannel..." -ForegroundColor Cyan
            $wc.DownloadFile($audioMeta.url, $audioVsix)

            Write-Host "==> Downloading openai.chatgpt v$($chatgptMeta.version) (win32-x64) via Windows Schannel..." -ForegroundColor Cyan
            $wc.DownloadFile($chatgptMeta.url, $chatgptVsix)

            Write-Host "==> Installing Codex extension into Positron..." -ForegroundColor Cyan
            & $positronCmd --install-extension $audioVsix --install-extension $chatgptVsix
            Write-Host "==> Installed openai.chatgpt ($($chatgptMeta.version)) and openai.codex-audio ($($audioMeta.version)) in Positron." -ForegroundColor Green
        } finally {
            if (Test-Path $tmpDir) {
                Remove-Item -Path $tmpDir -Recurse -Force -ErrorAction SilentlyContinue
            }
        }
    }
}

# 5. Optionally install/upgrade Codex CLI binary (openai-codex-cli-bin) via PyPI for terminal/headless use
if (-not $SkipCli) {
    Write-Host "==> Installing/upgrading openai-codex-cli-bin in $env:CONDA_PREFIX..." -ForegroundColor Cyan
    & $pyExe -m pip install --upgrade openai-codex-cli-bin

    $binCodex = Join-Path $env:CONDA_PREFIX "Lib\site-packages\codex_cli_bin\bin\codex.exe"
    $targetCodex = Join-Path $scriptsDir "codex.exe"

    if (-not (Test-Path $binCodex)) {
        throw "Could not locate codex.exe at $binCodex after pip install."
    }
    Copy-Item -Path $binCodex -Destination $targetCodex -Force
    Write-Host "==> Installed $(& $targetCodex --version) to $targetCodex" -ForegroundColor Green
}

# 6. Check API key environment variable
$keyVal = [Environment]::GetEnvironmentVariable($EnvKeyName, "Process")
if (-not $keyVal) {
    $keyVal = [Environment]::GetEnvironmentVariable($EnvKeyName, "User")
}

if ($keyVal) {
    Write-Host "==> Verified environment variable '$EnvKeyName' is set." -ForegroundColor Green
} else {
    Write-Warning "Environment variable '$EnvKeyName' is not set. Add your STARK API key under Windows User Environment Variables and restart Positron/your terminal."
}

# 7. Optionally start the background loopback bridge immediately
if ($StartBridge) {
    & (Join-Path $repoRoot "start-bridge.ps1") -Background -Restart
}

Write-Host "`nSetup complete. Start the bridge with '.\start-bridge.ps1 -Background' and open the Codex sidebar in Positron (reload Positron if it was already open)." -ForegroundColor Cyan
