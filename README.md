# codex-stark-bridge

A zero-dependency local loopback protocol bridge that enables **OpenAI Codex CLI** (`v0.173.0+`) to run full multi-turn agentic workflows against **GenAI.mil (STARK)** Gemini models on USACE GFE NIPR workstations.

## Problem Statement

1. **Protocol Mismatch:** Modern versions of OpenAI Codex CLI speak exclusively the OpenAI **Responses API** (`POST /v1/responses`), having retired `wire_api = "chat"`.
2. **STARK Passthrough Constraint:** On `api.genai.mil`, `POST /v1/responses` acts as a transparent passthrough to the upstream backend. While `POST /v1/chat/completions` works reliably for Gemini standard-lane (`-withtools`) models, upstream Gemini endpoints reject raw `/v1/responses` payloads with `HTTP 400 Bad Request`.
3. **GFE NIPR Constraints:** SaaS Codex accounts are unsupported on GFE NIPR, `npm` TLS validation fails without manual DoD Root CA `.pem` extraction, and Windows Restricted Token sandboxes block `powershell.exe` / `Rscript.exe` child execution.

## How It Works

`stark_bridge.py` runs locally on `http://localhost:11435/v1` using only Python's standard library (`http.server`, `urllib.request`, `ssl`, `json`). It translates Codex CLI `/v1/responses` requests (including `instructions`, multi-turn history, JSON Schema `tools`, and `function_call_output`) into standard `/v1/chat/completions` calls against `https://genai.mil`, caches Gemini `extra_content.google.thought_signature` tokens across turns, and streams back compliant Responses SSE events terminating in `response.completed`.

## Quickstart (GFE NIPR)

### 1. Install Codex CLI via PyPI (Bypasses `npm` & `.pem` Bundles)

Activate your approved Miniforge / ArcGIS Pro Conda environment (e.g., `arcgispro-py3-clone`) and install the precompiled Windows binary:

```powershell
pip install openai-codex-cli-bin
Copy-Item "\(env:CONDA_PREFIX\Lib\site-packages\codex_cli_bin\bin\codex.exe" "\)env:CONDA_PREFIX\Scripts\codex.exe" -Force
codex --version
```

### 2. Set Your GenAI.mil API Key

Store your scoped STARK API key in a Windows User Environment Variable (e.g., `GENAI_API_KEY`) and restart your terminal session so it inherits the variable:

```powershell
[bool]\$env:GENAI_API_KEY
```

### 3. Configure `~/.codex/config.toml`

Copy `config.example.toml` from this repository to `%USERPROFILE%\.codex\config.toml` and verify `env_key` matches your environment variable name:

```powershell
Copy-Item .\config.example.toml "\$env:USERPROFILE\.codex\config.toml"
```

### 4. Start the Local Bridge & Run Codex

In a dedicated terminal tab (or via `start-bridge.ps1`), launch the loopback bridge:

```powershell
python -u .\stark_bridge.py
```

In your project workspace terminal, verify connectivity and launch Codex:

```powershell
codex exec "Reply with OK and list the top-level files in this workspace."
codex
```

## Supported STARK Models (`Standard Lane`)

Only `-withtools` models run on STARK's **Standard Lane** (retaining system/developer instructions and tool definitions). Assist-lane models without `-withtools` drop system messages and ignore tools.

| Model ID | Tier / Notes |
| :--- | :--- |
| `gemini-4-hydrogen-withtools` | Recommended default for multi-hop `AGENTS.md` routing and refactoring |
| `gemini-4-carbon-withtools` | High-capability Gemini 4 standard-lane alternative |
| `gemini-4-neon-withtools` | Gemini 4 standard-lane alternative |
| `gemini-4-argon-withtools` | Balanced Gemini 4 standard-lane model |
| `gemini-3.8-flash-withtools` | Fast, low-latency model for quick iterations and routing checks |
| `gemini-3.5-flash-lite-withtools` | Lightweight 1× credit-weight model |
| `gemini-3.1-flash-lite-withtools` | Lightweight 1× credit-weight model |

## Troubleshooting

- **`UnboundLocalError` or hung stream on turn 2+:** Ensure `stark_bridge.py` is up to date so `EXTRA_CONTENT_BY_CALL_ID` preserves Gemini `thought_signature` metadata across tool calls.
- **`Command execution is blocked by security policy`:** Ensure `sandbox_mode = "danger-full-access"` is set in `%USERPROFILE%\.codex\config.toml` so Codex runs commands under your standard user token rather than a Windows Restricted Token.
- **Rate Limits & Key Expiration:** STARK responses include `X-RateLimit-Remaining-Credits-Day`, `X-RateLimit-Remaining-Tokens-Minute`, `X-Stark-Key-Expiring-Soon`, and `x-request-id` headers for quota tracking and support tickets.

## Related Documentation

- **Onboarding Guide:** [MVR Geospatial Data Science User Guide](https://github.io) (`ai-local-agentic-dev.qmd` / `ai-genai-mil.qmd`)
- **Repository Context & Routing Evaluation:** [`{reproducibleai}`](https://github.com)
