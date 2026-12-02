# ADR-0002: Translate `/v1/responses` to `/v1/chat/completions` via a Standard-Library Python Loopback Bridge

- Status: accepted
- Date: 2026-12-02

## Context

OpenAI Codex CLI (`v0.134.0+`, verified on `v0.144.4` and `v0.173.0`) retired `wire_api = "chat"` and communicates exclusively via `POST /v1/responses`. Empirical testing against `https://genai.mil` and inspection of the STARK OpenAPI specification (`/stark-api-docs/openapi.json`) confirmed that STARK's `/v1/responses` endpoint acts as a raw passthrough to the upstream backend. Upstream Gemini standard-lane backends implement `/v1/chat/completions` rather than OpenAI's Responses schema, causing direct Codex CLI calls to fail with `HTTP 400 Bad Request` or premature stream termination (`stream closed before response.completed`). Additionally, GFE workstations prohibit unapproved third-party proxy binaries and restrict `pip` installs outside approved Miniforge / ArcGIS Pro Conda environments.

## Decision

Implement `stark_bridge.py` as a local loopback HTTP/SSE proxy (`http://localhost:11435/v1`) written exclusively with Python's built-in standard library (`http.server.ThreadingHTTPServer`, `urllib.request`, `ssl`, `json`). The bridge accepts Codex CLI `/v1/responses` requests, translates them to standard `/v1/chat/completions` payloads against `https://genai.mil`, and emits compliant OpenAI Responses SSE frames terminating in an explicit `response.completed` event.

## Consequences

- **Easier:** Zero third-party Python dependencies (`fastapi`, `uvicorn`, `litellm`, `httpx`) are required; runs directly inside existing approved environments (`arcgispro-py3-clone` or `miniforge3`).
- **Harder:** We own the translation logic for message roles (`developer` -> `system`), tool definitions, tool call outputs, and SSE event framing as Codex CLI evolves.
- **Required:** A local background process (`stark_bridge.py`) must be listening on `localhost:11435` whenever Codex CLI runs.
- **Intentionally Unsupported:** Direct `wire_api = "responses"` connections from Codex CLI to `api.genai.mil` for Gemini models unless STARK introduces server-side Responses-to-Gemini translation in a future beta release.
