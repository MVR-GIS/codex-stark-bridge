# Checkpoint: Positron Codex GUI Extension Integration

- Updated: 2026-12-03
- Status: active

## Objective

Install and verify the official Codex VS Code extension (`openai.chatgpt`) in Positron working end-to-end against `stark_bridge.py` (`http://localhost:11435/v1`), then update the repository's installation scripts (`install-bridge.ps1`, `config.example.toml`, `README.md`) so users do not have to use the terminal CLI.

## Current state

- `openai.codex-audio` (`26.1123.101703`, `universal`) and `openai.chatgpt` (`26.51120.50957`, `win32-x64`) are installed in the user's Positron (`2026.11.1`) instance via local VSIX install.
- Direct `codex.exe app-server` JSON-RPC turns (including `commandExecution`) succeeded against `stark_bridge.py`.
- Live interactive chat from the Positron Codex sidebar failed with `403 Forbidden: Your team does not have access to this model` because without `model_catalog_json`, `app-server`'s `model/list` returned OpenAI's built-in models and the GUI composer sent `model = "gpt-6.2-sol"` (recorded in `~/.codex/state_5.sqlite`).
- No repository source files outside `dev/` have been modified yet (`install-bridge.ps1`, `config.example.toml`, `stark_bridge.py`, `README.md` are untouched).

## Completed

1. Diagnosed why `positron --install-extension openai.chatgpt` fails on GFE NIPR (`self signed certificate in certificate chain` in Node.js; `open-vsx.org` REST endpoints blocked by CBII).
2. Verified P3M (`https://p3m.dev/openvsx/latest/vscode/gallery/extensionquery` and `.../Microsoft.VisualStudio.Services.VSIXPackage?targetPlatform=win32-x64` -> `rspm-sync.rstudio.com`) downloads cleanly using `.NET System.Net.WebClient` (Windows Schannel, zero `.pem` bundles).
3. Installed `openai.codex-audio` and `openai.chatgpt` into Positron via `positron.cmd --install-extension <local.vsix>` and confirmed extension activation in `Codex.log`.
4. Verified `account/read` returns `requiresOpenaiAuth: false` with `model_provider = "genai-mil-stark"`.
5. Verified `model_catalog_json` schema requirements against bundled `codex.exe` (`0.171.0-alpha.13.2`) `app-server` and verified all 7 accessible `-withtools` models from `https://api.genai.mil/v1/models`.
6. Configured `pytest` (`pytest.ini`) and reusable test suites (`tests/test_stark_bridge.py`, `tests/test_config_and_catalog.py`, `tests/test_positron_codex_integration.py`) documented in [dev/workflows/testing.md](../../workflows/testing.md).

## Remaining

1. Create a STARK `stark_models.json` catalog for the 7 `-withtools` models and wire `model_catalog_json = "C:\\Users\\<user>\\.codex\\stark_models.json"` into `%USERPROFILE%\.codex\config.toml` (also verify `sandbox_mode = "danger-full-access"` in `~/.codex/config.toml` since the user's local file currently has `workspace-write`).
2. Reload Positron / restart the Codex extension host and test an interactive chat + tool call in the Positron Codex sidebar.
3. Verify whether `stark_bridge.py` needs any fallback handling or SSE adjustments for `openai.chatgpt` `app-server` requests (e.g., `apply_patch` `custom_tool_call` or `view_image`).
4. Update `install-bridge.ps1`, `config.example.toml`, `README.md`, and `dev/` (`goals`, `architecture`, `workflows`, accept `ADR-0007`) after interactive GUI testing passes.
5. Clean up temporary downloaded `.vsix` and schema files in scratch directory when finished.

## Evidence and verification

- `positron.cmd --list-extensions --show-versions`: confirmed `openai.chatgpt@26.51120.50957` and `openai.codex-audio@26.1123.101703`.
- `~/.codex/state_5.sqlite` (`threads` row `01a23dde-e384-7480-8015-93a27f8874fa`): confirmed GUI sent `model = "gpt-6.2-sol"` under `model_provider = "genai-mil-stark"` with `sandbox_policy = restricted`.
- `Codex.log`: confirmed `sampling_error=unexpected status 403 Forbidden: Your team does not have access to this model`.
- Python `subprocess` test of bundled `codex.exe app-server -c model_catalog_json=...`: confirmed `model/list` returns `gemini-4-hydrogen-withtools` (`isDefault: true`) and `turn/start` with `commandExecution` completes against `stark_bridge.py`.
- `GET https://api.genai.mil/v1/models`: confirmed 7 accessible `standard` lane `-withtools` models.
- `pytest` (default offline suite: 6/6 passed), `pytest -m "integration and not network and not stark"` (3/3 passed), and `pytest -m ""` (12/12 passed).

## Next safe action

Deploy a `stark_models.json` file to `%USERPROFILE%\.codex\stark_models.json`, set `model_catalog_json` (absolute path) in `%USERPROFILE%\.codex\config.toml`, reload Positron (`Developer: Reload Window`), and run a test prompt in the Codex GUI sidebar.

## Blockers or decisions

- Pending user confirmation on whether to keep `openai.chatgpt`'s bundled `codex.exe` (`0.171.0-alpha.13.2`) or set `chatgpt.cliExecutable` to Conda's `codex.exe` (`0.173.0`), and whether to auto-update `install-bridge.ps1` / `config.example.toml` / `README.md` as soon as the `model_catalog_json` fix is verified in the GUI.
- See proposed [ADR-0007](../../decisions/ADR-0007-positron-codex-gui-extension-and-model-catalog.md), [feature spec](../../features/positron-codex-gui-extension.md), and [model catalog schema](../../schemas/model-catalog-json.md).
