# Architecture: STARK Responses-to-Chat Loopback Bridge

## System Overview

`codex-stark-bridge` decouples OpenAI Codex's wire protocol (`POST /v1/responses`, used by both the Positron `openai.chatgpt` `app-server` extension and Codex CLI) from the upstream inference protocol supported by GenAI.mil STARK's Gemini backends (`POST /v1/chat/completions`).

```text
+-----------------------------------+  HTTP/SSE (/v1/responses)  +------------------------+
| Positron Codex GUI (openai.chatgpt)| ------------------------> |    stark_bridge.py     |
|   or Codex CLI (codex.exe v0.173+) | <------------------------ | (localhost:11435/v1)   |
+-----------------------------------+  response.created/.../     +------------------------+
                                         response.completed                   |
                                                                              | HTTPS (/v1/chat/completions)
                                                                              | Windows Schannel TLS
                                                                              v
                                                                 +------------------------+
                                                                 |   api.genai.mil/v1     |
                                                                 |  (STARK Gemini Proxy)  |
                                                                 +------------------------+
```

## Key Design Decisions

### 1. Standard-Library Python Only (`http.server` + `urllib.request`)
- **Decision:** Implement the loopback server using Python's built-in `ThreadingHTTPServer` and `urllib.request` with `ssl.create_default_context()`.
- **Rationale:** Zero third-party dependencies (`fastapi`, `uvicorn`, `httpx`, `litellm`) are required inside approved Miniforge / ArcGIS Pro Conda environments (`arcgispro-py3-clone`), and Python's default SSL context on Windows trusts the DoD Root CA certificates already provisioned in the OS certificate store without extracting multi-megabyte `.pem` bundles.

### 2. PyPI Binary Distribution (`openai-codex-cli-bin`) Over `npm`
- **Decision:** Install `codex.exe` via `pip install openai-codex-cli-bin` rather than `npm install -g @openai/codex`.
- **Rationale:** Node.js bundles its own OpenSSL trust store and fails TLS handshakes on GFE NIPR unless `NODE_EXTRA_CA_CERTS` is configured. The compiled Rust `codex.exe` binary uses native Windows Schannel TLS verification out of the box.

### 3. `localhost` Loopback Binding
- **Decision:** Configure `base_url = "http://localhost:11435/v1"` in `~/.codex/config.toml` rather than raw IPv4 literals (`127.0.0.1`).
- **Rationale:** Avoids corporate proxy/clipboard URL sanitization issues and integrates cleanly with Windows loopback exclusions.

### 4. Tool Schema Sanitization & Built-In Tool Mapping
- **Decision:** Translate Codex Responses API tool types (`function`, `local_shell`/`shell`, and `custom` tools such as `apply_patch`) into standard OpenAI Chat Completions `function` tool definitions while stripping JSON Schema keywords rejected by Gemini (`$schema`, `$id`, `additionalProperties`, `strict`).
- **Rationale:** Prevents upstream `HTTP 400 Bad Request` rejections when Codex sends complex nested schemas.

### 5. Stateful `thought_signature` Caching (`EXTRA_CONTENT_BY_CALL_ID`)
- **Decision:** Cache `tool_calls[].extra_content` (containing `google.thought_signature`) in memory keyed by `call_id` when parsing upstream responses, and re-attach `extra_content` to assistant `tool_calls` when reconstructing multi-turn message history.
- **Rationale:** Gemini 3.8 and Gemini 4 models emit cryptographic `thought_signature` tokens on tool calls and require them to be echoed back in subsequent turns to maintain reasoning continuity.

### 6. Synthetic Responses SSE Framing
- **Decision:** Issue non-streaming upstream requests (`"stream": false`) to `/v1/chat/completions` (with an SSE `data:` fallback parser in case the proxy streams anyway) and emit a deterministic sequence of OpenAI Responses SSE events (`response.created`, `response.output_item.added`, `response.output_text.delta` / `response.function_call_arguments.done`, `response.output_item.done`, and `response.completed`).
- **Rationale:** Guarantees Codex CLI always receives a well-formed terminal `response.completed` event instead of hanging or failing with `stream closed before response.completed`.

## Security Boundaries

- **Loopback Isolation:** `ThreadingHTTPServer` binds strictly to `127.0.0.1:11435`; no external network interfaces are exposed.
- **Credential Pass-Through:** `GENAI_API_KEY` is read from the local user environment or passed through from Codex's `Authorization: Bearer` header; secrets are never written to disk or logged to stdout.
- **Data Classification:** Inherits all GenAI.mil USG Information System rules (no classified data or PHI).
