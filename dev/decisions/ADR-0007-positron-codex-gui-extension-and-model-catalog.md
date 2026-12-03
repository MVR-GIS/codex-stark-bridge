# ADR-0007: Support Positron Codex GUI Extension (`openai.chatgpt`) via P3M Schannel VSIX Install and Custom `model_catalog_json`

- Status: proposed
- Date: 2026-12-03

## Context

Users prefer Positron's integrated Codex GUI (`openai.chatgpt`) over running the terminal CLI. Extending `codex-stark-bridge` to support the GUI extension on USACE GFE NIPR workstations surfaced four concrete technical findings from live testing against Positron `2026.11.1` (Code OSS `1.138.0`), `openai.chatgpt` `26.51120.50957`, and `stark_bridge.py`:

1. **Extension Installation TLS & Network Blockers:**
   - `positron --install-extension openai.chatgpt` fails inside Node.js with `self signed certificate in certificate chain` under DoD TLS inspection.
   - Direct `open-vsx.org` REST calls from PowerShell/Windows are blocked by CBII (`Website Blocked by CBII`).
   - Positron's default gallery (`https://p3m.dev/openvsx/latest/vscode/...`) is accessible and serves the extension assets (redirecting to `rspm-sync.rstudio.com`), and `.NET System.Net.WebClient` (Windows Schannel) downloads both `openai.codex-audio` (`26.1123.101703`, `universal`) and `openai.chatgpt` (`26.51120.50957`, `win32-x64`) cleanly without extracting DoD Root CA `.pem` bundles.
   - Positron CLI installs local `.vsix` files cleanly via `positron --install-extension <path-to-vsix>`.
2. **Authentication & `app-server` Compatibility:**
   - `openai.chatgpt` spawns its bundled `codex.exe` (`0.171.0-alpha.13.2`) in `app-server` JSON-RPC mode.
   - With `model_provider = "genai-mil-stark"` and `requires_openai_auth = false` in `%USERPROFILE%\.codex\config.toml`, `account/read` returns `requiresOpenaiAuth: false` and `account: null`, bypassing OpenAI SaaS login.
   - Direct `app-server` `thread/start` and `turn/start` (including `commandExecution` tool calls) succeeded end-to-end through `stark_bridge.py`.
3. **Why the Interactive GUI Returned `403 Forbidden` (`Your team does not have access to this model`):**
   - `state_5.sqlite` and `Codex.log` show that an interactive thread opened in the Positron GUI sent `model = "gpt-6.2-sol"` (the default from `codex.exe`'s built-in catalog returned by `model/list`), even though `config.toml` specifies `model = "gemini-4-hydrogen-withtools"`.
   - STARK rejects `gpt-6.2-sol` with `HTTP 403 Forbidden: Your team does not have access to this model`.
   - `codex.exe` supports `model_catalog_json = "<absolute-path>"` in `config.toml` (tested with `app-server` `model/list`). Supplying a STARK-only `model_catalog_json` replaces the built-in OpenAI model list with accessible `-withtools` Gemini models (`gemini-4-hydrogen-withtools`, etc.) and populates the GUI model picker. Note that `codex.exe` requires an absolute path (neither `~` nor `%USERPROFILE%` is expanded).
4. **Telemetry & Background Endpoints Blocked on NIPR:**
   - The extension webview logs `403`/fetch errors to `ab.chatgpt.com`, `chatgpt.com/ces/...`, and `/wham/usage`, plus `git ls-remote https://github.com/openai/plugins.git/` TLS warnings on startup; these are non-fatal for local `app-server` turns if the model is valid.

## Decision

Proposed architecture for GUI support:

1. **Extension Installation via P3M + Windows Schannel:** Download the `openai.codex-audio` (`universal`) and `openai.chatgpt` (`win32-x64`) `.vsix` packages from `https://p3m.dev/openvsx/latest/vscode/...` using `.NET WebClient` (Windows Schannel, no PEM bundles) and install them locally with `positron.cmd --install-extension`.
2. **STARK Model Catalog (`model_catalog_json`):** Deploy a repository-maintained STARK `model_catalog.json` (listing only verified `-withtools` models from `GET /v1/models` with required Codex catalog schema fields) to `%USERPROFILE%\.codex\stark_models.json` and reference its resolved absolute path in `%USERPROFILE%\.codex\config.toml`.
3. **Preserve CLI Compatibility:** Keep `openai-codex-cli-bin` / `codex` CLI working alongside the GUI extension, and evaluate whether `stark_bridge.py` also needs to remap/guard unknown OpenAI default model slugs or handle `sandbox_policy` differences from the extension (`workspace-write` vs `danger-full-access`).

## Consequences

- **Easier:** Users get a native Positron sidebar/panel GUI without Node.js PEM workarounds or ChatGPT SaaS login.
- **Harder:** `install-bridge.ps1` must manage VSIX downloads from P3M and write an absolute `model_catalog_json` path into `config.toml`; `model_catalog.json` schema fields (`support_verbosity`, `truncation_policy`, `base_instructions` or `model_messages`, etc.) must stay compatible with the bundled `codex.exe` version.
- **Required:** Interactive testing in the Positron Codex sidebar after configuring `model_catalog_json` (and checking `sandbox_mode` / `approval_policy` behavior in the GUI) before accepting this ADR and updating onboarding procedures.
- **Intentionally Unsupported:** Direct `positron --install-extension openai.chatgpt` over Node.js without Schannel VSIX download, and DoD Root CA `.pem` bundle extraction.
