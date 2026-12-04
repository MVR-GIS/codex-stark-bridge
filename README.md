# codex-stark-bridge

A zero-dependency local loopback protocol bridge enabling **OpenAI Codex** (both the **Codex VS Code/Positron GUI extension** `openai.chatgpt` and the **Codex CLI** `v0.173.0+`) to run multi-turn agentic workflows against **GenAI.mil (STARK)** Gemini models on USACE GFE NIPR workstations.

## Problem Statement

1. **Protocol Mismatch:** Modern OpenAI Codex (`app-server` for the Positron/VS Code GUI and CLI) requires the OpenAI **Responses API** (`POST /v1/responses`) and no longer supports legacy chat wires.
2. **STARK Passthrough Constraint:** On `api.genai.mil`, raw `/v1/responses` payloads are rejected with `HTTP 400 Bad Request`, whereas standard `/v1/chat/completions` endpoints work reliably for Gemini `-withtools` models.
3. **GFE NIPR Constraints:** OpenAI SaaS accounts are unsupported, Node.js/npm and Positron's built-in extension downloader fail TLS validation without DoD Root CA `.pem` workarounds, and Windows Restricted Token sandboxes trigger admin prompts or block child processes.

## How It Works

`stark_bridge.py` operates locally on `http://localhost:11435/v1` via standard Python libraries (`http.server`, `urllib.request`, `ssl`, `json`). It translates Codex `/v1/responses` traffic (including instructions, IDE context items, history, JSON Schema tools, and function outputs) into `/v1/chat/completions` calls against `https://api.genai.mil`, preserves `thought_signature` tokens across turns, and streams back compliant SSE events ending in `response.completed`.

## Quickstart (Positron GUI — GFE NIPR)

### 1. Set Your GenAI.mil API Key

Save your STARK API key to a Windows User Environment Variable (default: `GENAI_API_KEY`):

```powershell
[bool]$env:GENAI_API_KEY
```

### 2. Clone & Run `install-bridge.ps1`

Clone the repository, activate your approved Conda environment (e.g., `arcgispro-py3-clone`), and run the installer:

```powershell
git clone https://github.com/MVR-GIS/codex-stark-bridge.git
cd codex-stark-bridge

conda activate arcgispro-py3-clone
.\install-bridge.ps1 -StartBridge
```

The installer:
- Deploys `stark_bridge.py` and `stark_models.json` to `%USERPROFILE%\.codex\`.
- Writes `%USERPROFILE%\.codex\config.toml` from `config.example.toml` with the absolute `model_catalog_json` path so the Codex GUI exposes only STARK `-withtools` models (preventing `403` errors from OpenAI default models).
- Resolves `openai.chatgpt` (`win32-x64`) and `openai.codex-audio` (`universal`) from Posit Public Package Manager (`p3m.dev`) and downloads/installs them into Positron via Windows Schannel (no `.pem` bundle required).
- Installs/upgrades `openai-codex-cli-bin` into `$env:CONDA_PREFIX\Scripts\codex.exe` for optional headless/CLI workflows (pass `-SkipCli` to skip).

### 3. Open the Codex Sidebar in Positron

1. If the bridge is not already running, launch it in the background:

   ```powershell
   .\start-bridge.ps1 -Background
   ```

2. Open (or reload) **Positron** and click the **Codex** icon in the Activity Bar / Sidebar.
3. Verify the model picker shows **Gemini 4 Hydrogen (STARK)** (`gemini-4-hydrogen-withtools`) and permissions are set to **Full access** (`sandbox_mode = "danger-full-access"` in `config.toml` avoids Windows Sandbox UAC admin prompts).
4. Start chatting—no ChatGPT login or terminal interaction is required.

### Optional: CLI / Headless Verification

```powershell
codex exec "Reply with OK and list the top-level files in this workspace."
```

## Supported STARK Models (`Standard Lane`)

Only `-withtools` variants are supported on STARK's Standard Lane (defined in `stark_models.json`):

| Model ID | Notes |
| :--- | :--- |
| `gemini-4-hydrogen-withtools` | Recommended default for multi-turn routing and refactoring |
| `gemini-4-carbon-withtools` | High-capability standard-lane alternative |
| `gemini-4-neon-withtools` | Standard-lane alternative |
| `gemini-4-argon-withtools` | Balanced standard-lane model |
| `gemini-3.8-flash-withtools` | Low-latency model for quick iterations |
| `gemini-3.5-flash-lite-withtools` | Lightweight 1× credit-weight model |
| `gemini-3.1-flash-lite-withtools` | Lightweight 1× credit-weight model |

Switch models in the Positron Codex model picker (or via `codex --model gemini-3.8-flash-withtools` in CLI mode).

## Testing

Run the fast offline `pytest` suite (`tests/`):

```powershell
pytest
```

Run local Positron/`app-server` checks or the full live-STARK end-to-end suite (see `dev/workflows/testing.md`):

```powershell
pytest -m "integration and not network and not stark"
pytest -m ""
```

## Troubleshooting

- **Upgrading:** Run `git pull` and re-run `.\install-bridge.ps1` (retains existing `config.toml`; pass `-ForceConfig` to regenerate from `config.example.toml`).
- **403 `Your team does not have access to this model`:** Verify `model_catalog_json` in `%USERPROFILE%\.codex\config.toml` points to the absolute path of `%USERPROFILE%\.codex\stark_models.json` and reload Positron.
- **Admin / Windows Sandbox Prompt or Policy Blocks:** Verify `sandbox_mode = "danger-full-access"` is set in `%USERPROFILE%\.codex\config.toml` and **Full access** is selected in the Codex sidebar.
- **Port Conflicts:** Check active bindings with `Get-NetTCPConnection -LocalPort 11435` before starting the bridge.
- **Rate Limits & Quotas:** Monitor headers such as `X-RateLimit-Remaining-Credits-Day` and `X-Stark-Key-Expiring-Soon`.

## Related Documentation

- **Onboarding Guide:** [MVR Geospatial Data Science User Guide](https://github.io)
- **Repository Context & Routing Evaluation:** [`{reproducibleai}`](https://github.com)
