# ADR-0007: Support Positron Codex GUI Extension (`openai.chatgpt`) via P3M Schannel VSIX Install and Custom `model_catalog_json`

- Status: accepted
- Date: 2026-12-03

## Context

Users expect a clean IDE GUI rather than a terminal CLI. Extending `codex-stark-bridge` to support the official **Codex – OpenAI's coding agent** extension (`openai.chatgpt`) in Positron on USACE GFE NIPR workstations surfaced five concrete technical requirements verified during live testing on Positron `2026.11.1` (Code OSS `1.138.0`), `openai.chatgpt` `26.51120.50957`, and `stark_bridge.py`:

1. **Extension Installation TLS & Network Blockers:**
   - `positron --install-extension openai.chatgpt` fails inside Node.js with `self signed certificate in certificate chain` under DoD TLS inspection.
   - Direct `open-vsx.org` REST calls and PowerShell `Invoke-RestMethod` calls to `p3m.dev` can be blocked by CBII / return HTTP 403, whereas Python's `urllib.request` with `ssl.create_default_context()` (Windows OS cert store) resolves `https://p3m.dev/openvsx/latest/vscode/gallery/extensionquery` and the 307 redirect to `https://rspm-sync.rstudio.com/openvsx/v1/vsix/...`, and `.NET System.Net.WebClient` (Windows Schannel) downloads the `.vsix` files cleanly without extracting DoD Root CA `.pem` bundles.
   - Positron CLI installs local `.vsix` files cleanly via `positron.cmd --install-extension <path-to-vsix>`.
2. **Authentication & `app-server` Compatibility:**
   - `openai.chatgpt` spawns its bundled `codex.exe` (`0.171.0-alpha.13.2`) in `app-server` JSON-RPC mode.
   - With `model_provider = "genai-mil-stark"` and `requires_openai_auth = false` in `%USERPROFILE%\.codex\config.toml`, `account/read` returns `requiresOpenaiAuth: false` and `account: null`, bypassing OpenAI SaaS login.
3. **Custom Model Catalog (`model_catalog_json`):**
   - Without `model_catalog_json`, `codex app-server`'s `model/list` returns OpenAI's built-in catalog (`gpt-6.2-sol`), causing the GUI composer to override `config.toml`'s `model` and trigger `HTTP 403 Forbidden: Your team does not have access to this model` on STARK.
   - Deploying `stark_models.json` to `%USERPROFILE%\.codex\stark_models.json` and setting `model_catalog_json` (absolute path) in `config.toml` exposes only the 7 accessible STARK `-withtools` Gemini models in the Positron Codex model picker.
4. **IDE Context (`ide_context`) Orphan Tool Outputs:**
   - The extension injects `ide_context` as `type: "function_call_output"` without a `call_id` or preceding `function_call`. `stark_bridge.py` converts orphan `function_call_output` / `custom_tool_call_output` items into `role: "user"` context messages so STARK does not reject them with `HTTP 400 bad_request`.
5. **Non-Admin GFE Windows Sandbox:**
   - Setting `sandbox_mode = "danger-full-access"` in `config.toml` (and choosing **Full access** in the extension) avoids the extension's Windows Sandbox elevation prompt for non-admin GFE users, consistent with [ADR-0006](ADR-0006-gfe-windows-sandbox-and-user-config-toml.md).

## Decision

1. **Automated GUI Extension Installation:** Update `install-bridge.ps1` (backed by `resolve_extension_vsix.py`) to resolve `openai.codex-audio` (`universal`) and `openai.chatgpt` (`win32-x64`) from P3M via Python `ssl.create_default_context()`, download the `.vsix` packages via `.NET WebClient` (Windows Schannel, zero `.pem` bundles), and install them into Positron via `positron.cmd --install-extension`.
2. **Bundled STARK Model Catalog:** Maintain `stark_models.json` in the repository, deploy it to `%USERPROFILE%\.codex\stark_models.json`, and populate `model_catalog_json` in `%USERPROFILE%\.codex\config.toml` from `config.example.toml`.
3. **Orphan `ide_context` Normalization:** Maintain orphan `function_call_output` / `custom_tool_call_output` -> `role: "user"` translation in `stark_bridge.py`.
4. **CLI Coexistence:** Keep `openai-codex-cli-bin` installation enabled by default in `install-bridge.ps1` (with `-SkipCli`) so headless `codex exec` / `{reproducibleai}` evaluations continue working alongside the GUI.

## Consequences

- **Easier:** Teammates run `.\install-bridge.ps1 -StartBridge`, open the Codex sidebar in Positron, and immediately use Gemini 4 Hydrogen in a clean GUI without terminal commands, ChatGPT login, admin elevation, or `.pem` bundles.
- **Harder:** `install-bridge.ps1` depends on P3M Open VSX availability and `stark_models.json` schema compatibility with the bundled `codex.exe` version.
- **Required:** Users on existing installs must ensure `model_catalog_json` is set to the absolute `%USERPROFILE%\.codex\stark_models.json` path and `sandbox_mode = "danger-full-access"` is active in `~/.codex/config.toml` (or pass `-ForceConfig`).
- **Intentionally Unsupported:** Direct `positron --install-extension openai.chatgpt` over Node.js without Schannel VSIX download, and DoD Root CA `.pem` bundle extraction.
