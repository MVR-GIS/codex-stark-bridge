# codex-stark-bridge

A zero-dependency local loopback protocol bridge enabling **OpenAI Codex CLI** (`v0.173.0+`) to run multi-turn agentic workflows against **GenAI.mil (STARK)** Gemini models on USACE GFE NIPR workstations.

## Problem Statement

1. **Protocol Mismatch:** Modern OpenAI Codex CLI versions require the OpenAI **Responses API** (`POST /v1/responses`) and no longer support legacy chat wires.
2. **STARK Passthrough Constraint:** On `api.genai.mil`, raw `/v1/responses` payloads are rejected with `HTTP 400 Bad Request`, whereas standard `/v1/chat/completions` endpoints work reliably for Gemini `-withtools` models.
3. **GFE NIPR Constraints:** SaaS accounts are unsupported, `npm` TLS validations fail without manual DoD Root CA extraction, and Windows sandboxes block child process execution.

## How It Works

`stark_bridge.py` operates locally on `http://localhost:11435/v1` via standard Python libraries (`http.server`, `urllib.request`, `ssl`, `json`). It translates Codex CLI `/v1/responses` traffic (including instructions, history, JSON Schema tools, and function outputs) into `/v1/chat/completions` calls against `https://genai.mil`, preserves thought signatures across turns, and streams back compliant SSE events ending in `response.completed`.

## Quickstart (GFE NIPR)

### 1. Set Your GenAI.mil API Key

Save your STARK API key to a Windows User Environment Variable (default: `GENAI_API_KEY`) and restart your terminal:

```powershell
[bool]\$env:GENAI_API_KEY
```

### 2. Clone & Run `install-bridge.ps1`

Clone the repository, activate your approved Conda environment (e.g., `arcgispro-py3-clone`), and run the installer:

```powershell
git clone https://github.com
cd codex-stark-bridge

conda activate arcgispro-py3-clone
.\install-bridge.ps1
```

The script installs/upgrades `openai-codex-cli-bin` via PyPI, copies `codex.exe` to `$env:CONDA_PREFIX\Scripts\`, deploys `stark_bridge.py` to `%USERPROFILE%\.codex\stark_bridge.py`, and initializes `%USERPROFILE%\.codex\config.toml` from `config.example.toml`.

### 3. Start the Local Bridge & Run Codex

In a separate terminal or via `start-bridge.ps1`, launch the loopback proxy:

```powershell
.\start-bridge.ps1
```

In your workspace terminal, verify connectivity and execute Codex commands:

```powershell
codex exec "Reply with OK and list the top-level files in this workspace."
codex
```

## Supported STARK Models (`Standard Lane`)

Only `-withtools` variants are supported on STARK's Standard Lane:

| Model ID | Notes |
| :--- | :--- |
| `gemini-4-hydrogen-withtools` | Recommended default for multi-turn routing and refactoring |
| `gemini-4-carbon-withtools` | High-capability standard-lane alternative |
| `gemini-4-neon-withtools` | Standard-lane alternative |
| `gemini-4-argon-withtools` | Balanced standard-lane model |
| `gemini-3.8-flash-withtools` | Low-latency model for quick iterations |
| `gemini-3.5-flash-lite-withtools` | Lightweight 1× credit-weight model |
| `gemini-3.1-flash-lite-withtools` | Lightweight 1× credit-weight model |

Switch models using `--model`:

```powershell
codex --model gemini-3.8-flash-withtools
```

## Troubleshooting

- **Upgrading:** Run `git pull` and re-run `.\install-bridge.ps1` (retains existing `config.toml`).
- **Security Policy Blocks:** Verify `sandbox_mode = "danger-full-access"` is configured in `%USERPROFILE%\.codex\config.toml`.
- **Port Conflicts:** Check active bindings with `Get-NetTCPConnection -LocalPort 11435` before starting the bridge.
- **Rate Limits & Quotas:** Monitor headers such as `X-RateLimit-Remaining-Credits-Day` and `X-Stark-Key-Expiring-Soon`.

## Related Documentation

- **Onboarding Guide:** [MVR Geospatial Data Science User Guide](https://github.io)
- **Repository Context & Routing Evaluation:** [`{reproducibleai}`](https://github.com)
