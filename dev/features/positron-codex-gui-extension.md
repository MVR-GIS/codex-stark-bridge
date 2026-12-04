# Feature: Positron Codex GUI Extension Integration

- **Status:** Verified working in Positron (`2026.11.1`) and automated in `install-bridge.ps1`
- **Related Decisions:** [ADR-0007](../decisions/ADR-0007-positron-codex-gui-extension-and-model-catalog.md) (accepted), [ADR-0001](../decisions/ADR-0001-use-codex-cli-over-posit-assistant.md), [ADR-0003](../decisions/ADR-0003-install-codex-via-pypi-and-use-windows-schannel.md), [ADR-0004](../decisions/ADR-0004-restrict-profiles-to-stark-standard-lane-models.md), [ADR-0006](../decisions/ADR-0006-gfe-windows-sandbox-and-user-config-toml.md)
- **Related Schemas:** [Wire-Protocol & Configuration Contracts](../schemas/wire-and-config-contracts.md), [Model Catalog Schema](../schemas/model-catalog-json.md)

## Overview

Enables running the official **Codex – OpenAI's coding agent** VS Code extension (`openai.chatgpt`) inside Positron on USACE GFE NIPR workstations, backed by the local `stark_bridge.py` loopback proxy (`http://localhost:11435/v1`) so end users never need to use the terminal CLI.

## Architecture & Runtime Behavior

### 1. Extension Acquisition & Install (P3M + Windows Schannel)
- `resolve_extension_vsix.py` queries `https://p3m.dev/openvsx/latest/vscode/gallery/extensionquery` using Python's `ssl.create_default_context()` (Windows OS cert store) and resolves the `rspm-sync.rstudio.com` VSIX download URLs for `openai.codex-audio` (`universal`) and `openai.chatgpt` (`win32-x64`).
- `install-bridge.ps1` downloads both `.vsix` files via `.NET System.Net.WebClient` (Windows Schannel, zero `.pem` bundles) and installs them with `positron.cmd --install-extension`.

### 2. Extension Runtime & `app-server` Behavior
- The extension spawns its bundled `codex.exe` (`0.171.0-alpha.13.2`) via `codex app-server` over stdio JSON-RPC.
- With `model_provider = "genai-mil-stark"` and `requires_openai_auth = false` in `%USERPROFILE%\.codex\config.toml`, `account/read` reports `requiresOpenaiAuth: false` and skips OpenAI sign-in.

### 3. Model Selection (`stark_models.json` / `model_catalog_json`)
- `install-bridge.ps1` deploys `stark_models.json` to `%USERPROFILE%\.codex\stark_models.json` and writes its absolute path into `model_catalog_json` in `%USERPROFILE%\.codex\config.toml`.
- `app-server`'s `model/list` returns only the 7 accessible STARK `-withtools` models, defaulting to `gemini-4-hydrogen-withtools`.

### 4. IDE Context (`ide_context`) & Non-Admin Windows Sandbox
- `stark_bridge.py` translates orphan `function_call_output` / `custom_tool_call_output` items (such as the extension's `ide_context` payload, which omits `call_id`) into `role: "user"` `[ide_context]` messages so STARK does not return `HTTP 400 bad_request`.
- `sandbox_mode = "danger-full-access"` in `config.toml` (paired with **Full access** in the sidebar) avoids Windows Sandbox UAC admin elevation prompts on non-admin GFE workstations.
