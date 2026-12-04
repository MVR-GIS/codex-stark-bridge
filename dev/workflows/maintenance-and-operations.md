# Operational & Maintenance Workflows (GFE NIPR)

## Install / Upgrade (`install-bridge.ps1`)

1. Activate an approved Conda environment (e.g., `conda activate arcgispro-py3-clone`).
2. Run `.\install-bridge.ps1 -StartBridge` (pass `-ForceConfig` to regenerate `%USERPROFILE%\.codex\config.toml` from `config.example.toml` with backup; pass `-SkipCli` or `-SkipExtension` to limit scope).
3. The installer deploys `stark_bridge.py` and `stark_models.json` to `%USERPROFILE%\.codex\`, resolves `openai.codex-audio` and `openai.chatgpt` VSIX URLs from P3M via `resolve_extension_vsix.py`, downloads them via Windows Schannel (`.NET WebClient`), installs them via `positron.cmd --install-extension`, and updates `openai-codex-cli-bin` in Conda.

## Bridge & Positron GUI Operations

- Start or recycle the background bridge on `http://localhost:11435/v1`: `.\start-bridge.ps1 -Background -Restart`
- Verify STARK model access and full test harness: `pytest -m ""` (or offline checks with `pytest`; see [testing.md](testing.md)).
- Headless `{reproducibleai}` routing evaluations continue to use `codex.exe` in `$env:CONDA_PREFIX\Scripts\`.
