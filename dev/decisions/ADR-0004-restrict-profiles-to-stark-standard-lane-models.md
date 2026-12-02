# ADR-0004: Restrict Codex Profiles to STARK Standard-Lane (`-withtools`) Models

- Status: accepted
- Date: 2026-12-02

## Context

`GET https://genai.mil` exposes two distinct execution lanes:
1. **Assist Lane** (e.g., `gemini-4-hydrogen`, `gemini-4-argon`, `gemini-3.8-flash`): Grounded in enterprise search at 0 credit cost, but explicitly discards `system`/`developer` instructions and ignores `tools` / function calling.
2. **Standard Lane** (e.g., `gemini-4-hydrogen-withtools`, `gemini-4-carbon-withtools`, `gemini-4-argon-withtools`, `gemini-3.8-flash-withtools`): Direct model inference supporting system prompts, tool calling, vision, and structured outputs.

Codex CLI relies entirely on system/developer instructions and tool definitions (`exec_command`, `apply_patch`, `web_search`) to operate as an agent.

## Decision

Configure Codex CLI exclusively with STARK **Standard Lane (`-withtools`)** model IDs, setting `gemini-4-hydrogen-withtools` as the default flagship model for multi-hop `AGENTS.md` reasoning and `gemini-3.8-flash-withtools` as the fast/low-credit alternative.

## Consequences

- **Easier:** Guarantees system instructions and tool definitions are honored by upstream Gemini models rather than silently dropped.
- **Harder:** Standard-lane calls consume discrete STARK daily credits (`1×` input / `2×` output weights for Flash/Gemini 4 models) and are subject to team model-scope allowlists.
- **Required:** Users must verify their team API key scope via `GET /v1/models` before selecting a model ID.
- **Intentionally Unsupported:** Assist-lane models (without the `-withtools` suffix) inside Codex CLI.
