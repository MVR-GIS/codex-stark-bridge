[CmdletBinding()]
param(
    [int]$Port = 11435,
    [switch]$Background,
    [switch]$Restart
)

$ErrorActionPreference = "Stop"

# 1. Resolve deployed stark_bridge.py (fallback to repo copy if not yet installed)
$codexBridge = Join-Path $env:USERPROFILE ".codex\stark_bridge.py"
$repoBridge = Join-Path $PSScriptRoot "stark_bridge.py"
$bridgeScript = if (Test-Path $codexBridge) { $codexBridge } else { $repoBridge }

if (-not (Test-Path $bridgeScript)) {
    throw "Could not locate stark_bridge.py at $codexBridge or $repoBridge. Run .\install-bridge.ps1 first."
}

# 2. Check for existing listeners on port 11435 (prevents duplicate socket binding)
$existing = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
if ($existing) {
    $pids = $existing | Select-Object -ExpandProperty OwningProcess -Unique
    if ($Restart) {
        Write-Host "==> Stopping existing bridge listener(s) on port $Port (PID: $($pids -join ', '))..." -ForegroundColor Yellow
        $pids | ForEach-Object { Stop-Process -Id $_ -Force -ErrorAction SilentlyContinue }
        Start-Sleep -Milliseconds 500
    } else {
        Write-Host "==> STARK bridge is already listening on http://localhost:$Port/v1 (PID: $($pids -join ', '))." -ForegroundColor Green
        Write-Host "    Pass -Restart to recycle the running instance." -ForegroundColor DarkGray
        exit 0
    }
}

# 3. Resolve Python executable from active Conda env or default arcgispro-py3-clone path
$pyExe = if ($env:CONDA_PREFIX -and (Test-Path (Join-Path $env:CONDA_PREFIX "python.exe"))) {
    Join-Path $env:CONDA_PREFIX "python.exe"
} else {
    $defaultCondaPy = Join-Path $env:USERPROFILE "AppData\Local\ESRI\conda\envs\arcgispro-py3-clone\python.exe"
    if (Test-Path $defaultCondaPy) { $defaultCondaPy } else { "python.exe" }
}

# 4. Launch bridge either in a visible diagnostic terminal window or hidden background process
if ($Background) {
    Start-Process -FilePath $pyExe -ArgumentList "-u", "`"$bridgeScript`"" -WindowStyle Hidden
    Start-Sleep -Seconds 1
    if (Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue) {
        Write-Host "==> Started STARK bridge in background on http://localhost:$Port/v1" -ForegroundColor Green
    } else {
        throw "Bridge failed to bind to port $Port. Run without -Background to inspect console output."
    }
} else {
    Write-Host "==> Launching STARK bridge window on http://localhost:$Port/v1..." -ForegroundColor Cyan
    Start-Process -FilePath "powershell.exe" -ArgumentList "-NoExit", "-Command", "& `"$pyExe`" -u `"$bridgeScript`""
}
