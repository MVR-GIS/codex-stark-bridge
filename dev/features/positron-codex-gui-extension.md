# Feature: Positron Codex GUI Extension Integration (Experimental / In Progress)

- **Status:** Prototype tested; pending `model_catalog_json` wiring and interactive GUI verification
- **Related Decisions:** [ADR-0007](../decisions/ADR-0007-positron-codex-gui-extension-and-model-catalog.md) (proposed), [ADR-0001](../decisions/ADR-0001-use-codex-cli-over-posit-assistant.md), [ADR-0003](../decisions/ADR-0003-install-codex-via-pypi-and-use-windows-schannel.md), [ADR-0004](../decisions/ADR-0004-restrict-profiles-to-stark-standard-lane-models.md)
- **Related Schemas:** [Wire-Protocol & Configuration Contracts](../schemas/wire-and-config-contracts.md)

## Overview

Enables running the official **Codex – OpenAI's coding agent** VS Code extension (`openai.chatgpt`) inside Positron on USACE GFE NIPR workstations, backed by the local `stark_bridge.py` loopback proxy (`http://localhost:11435/v1`) rather than ChatGPT SaaS accounts.

## Observed Behavior & Constraints

### 1. Extension Acquisition & Install (P3M + Windows Schannel)
- **Extension ID:** `openai.chatgpt` (verified `win32-x64` VSIX `26.51120.50957` on P3M, ~387.7 MB) with extension pack dependency `openai.codex-audio` (`26.1123.101703`, `universal`, ~1.9 MB).
- **Direct Positron CLI Failure:** `positron.cmd --install-extension openai.chatgpt` fails in Node.js with `self signed certificate in certificate chain` on GFE NIPR. `open-vsx.org` REST URLs are also blocked by CBII from PowerShell.
- **Working Download Mechanism:** Querying `https://p3m.dev/openvsx/latest/vscode/gallery/extensionquery` and fetching `Microsoft.VisualStudio.Services.VSIXPackage?targetPlatform=win32-x64` (redirects 307 to `https://rspm-sync.rstudio.com/openvsx/v1/vsix/...`) succeeds via Windows Schannel (`.NET System.Net.WebClient`), after which `positron.cmd --install-extension <local.vsix>` installs cleanly.

### 2. Extension Runtime & `app-server` Behavior
- The extension spawns its bundled `codex.exe` (`0.171.0-alpha.13.2` in `%USERPROFILE%\.positron\extensions\openai.chatgpt-26.51120.50957\bin\windows-x86_64\codex.exe`) using `codex app-server` over stdio JSON-RPC.
- Setting `model_provider = "genai-mil-stark"` with `requires_openai_auth = false` in `%USERPROFILE%\.codex\config.toml` causes `account/read` to report `requiresOpenaiAuth: false`, allowing the extension to skip OpenAI sign-in.
- Direct `app-server` tests (`thread/start` + `turn/start`) confirmed multi-turn `commandExecution` tool calls succeed against `stark_bridge.py`.

### 3. Model Selection & `model_catalog_json` Requirement
- Without a custom catalog, `codex app-server`'s `model/list` returns the 14 built-in OpenAI slugs (defaulting to `gpt-6.2-sol`), causing the GUI composer to override `config.toml`'s `model = "gemini-4-hydrogen-withtools"` and send `gpt-6.2-sol` to `http://localhost:11435/v1/responses`.
- STARK rejects `gpt-6.2-sol` with `HTTP 403 Forbidden: Your team does not have access to this model`.
- Configuring `model_catalog_json = "<absolute-path-to-stark_models.json>"` in `config.toml` makes `model/list` return only the custom STARK models and causes `codex` to emit the full tool set (`exec_command`, `write_stdin`, `request_user_input`, `apply_patch`, `view_image`, etc.).

### 4. Known Open Issues to Resolve Before Updating Install Procedures
1. Deploy and wire `stark_models.json` (`model_catalog_json`) for the 7 accessible STARK `-withtools` models (`gemini-4-hydrogen-withtools`, `gemini-4-carbon-withtools`, `gemini-4-neon-withtools`, `gemini-4-argon-withtools`, `gemini-3.8-flash-withtools`, `gemini-3.5-flash-lite-withtools`, `gemini-3.1-flash-lite-withtools`).
2. Verify in the live Positron Codex sidebar that a user turn succeeds end-to-end (no `403` and no `sandbox_mode` restricted-token errors—note `state_5.sqlite` showed the GUI sent a `restricted` sandbox policy when `~/.codex/config.toml` had `sandbox_mode = "workspace-write"`).
3. Update `install-bridge.ps1`, `config.example.toml`, `README.md`, and `dev/workflows/` once interactive GUI verification passes.
