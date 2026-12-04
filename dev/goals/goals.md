# Project Goals & Roadmap: `codex-stark-bridge`

## Primary Objective

Provide USACE geospatial data scientists on GFE NIPR workstations with a reliable, maintainable, zero-SaaS-egress agentic coding environment powered by **OpenAI Codex** (Positron GUI extension `openai.chatgpt` and **Codex CLI**) and **GenAI.mil (STARK)** Gemini models—supporting hierarchical `AGENTS.md` routing and `{reproducibleai}` evaluation workflows.

## Active Goals (Phase 0 Open Beta)

1. **Reliable Multi-Turn Agentic Execution**
   - Maintain 100% compatibility between Codex (`openai.chatgpt` `app-server` and Codex CLI `v0.173.0+`) `/v1/responses` payloads and STARK `/v1/chat/completions` standard-lane models (`-withtools`).
   - Preserve Gemini `extra_content.google.thought_signature` across multi-step tool loops (`exec_command`, `apply_patch`, `web_search`) and normalize extension-injected `ide_context` items.
2. **Zero-Friction GFE NIPR Onboarding (Positron GUI First)**
   - Eliminate manual DoD Root CA `.pem` extraction, `npm` TLS workarounds, and terminal-only workflows by installing `openai.chatgpt` (`win32-x64`) + `openai.codex-audio` from P3M via Windows Schannel in `install-bridge.ps1`.
   - Provide `stark_models.json`, sanitized `config.example.toml`, and PowerShell auto-start helpers (`start-bridge.ps1`) so teammates can open the Positron Codex sidebar and start chatting in under 5 minutes.
3. **Integration with `{reproducibleai}`**
   - Enable `reproducibleai::check_agentic_routing_prerequisites()` and `reproducibleai::run_agentic_routing_evaluation()` to execute live read-only `codex exec` routing benchmarks on GFE workstations using STARK credits.

## Near-Term Enhancements

- **Quota & Key-Expiration Telemetry:** Surface STARK response headers (`X-RateLimit-Remaining-Credits-Day`, `X-RateLimit-Remaining-Tokens-Minute`, `X-Stark-Key-Expiring-Soon`, and `x-request-id`) in bridge logs and warn when daily credits drop below 10% or API key expiration is within 7 days.
- **Upstream Streaming Pass-Through:** Optionally stream incremental `delta.content` chunks from STARK directly into `response.output_text.delta` SSE events to reduce perceived time-to-first-token on long synthesis turns.
- **Native `/v1/responses` Feature Flag:** Add a configuration toggle to bypass translation if/when GenAI.mil STARK enables native Responses API translation for Gemini backends in future beta phases.

## Non-Goals

- **No External SaaS Routing:** This bridge targets `api.genai.mil` exclusively and will never route traffic to commercial endpoints.
- **No Embedding Inside `{reproducibleai}`:** Keep the Python loopback bridge decoupled from the local-first `{reproducibleai}` R package so the R package remains self-contained and dependency-light.
