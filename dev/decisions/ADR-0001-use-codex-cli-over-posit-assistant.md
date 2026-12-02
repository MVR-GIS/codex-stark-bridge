# ADR-0001: Use OpenAI Codex CLI Over Posit Assistant's Built-In Agent for Multi-Turn Routing

- Status: accepted
- Date: 2026-12-02

## Context

We require a full multi-turn agentic coding workflow on USACE GFE NIPR workstations capable of executing shell/R commands and traversing conditional `AGENTS.md` routing trees (`{reproducibleai}`) across multi-repo workspaces. Testing Posit Assistant's built-in agent connected to GenAI.mil STARK via a custom `openai-compatible` provider revealed that sessions consistently choke around ~150,000 tokens and ~12 turns, requiring brittle manual `/compact` and `/microcompact` intervention and custom JSON schema tuning (`maxContextLength`, `modelTiers`).

## Decision

Adopt **OpenAI Codex CLI** (`v0.173.0+`) as the primary agentic harness for multi-repo and `AGENTS.md`-routed workflows, rather than relying on Posit Assistant's built-in agent loop. Positron remains the primary interactive IDE and R/Python console, while Codex CLI runs inside Positron's integrated terminal.

## Consequences

- **Easier:** Native hierarchical `AGENTS.md` progressive disclosure, automatic context compaction across 1M-token windows, and direct compatibility with `{reproducibleai}` evaluation functions (`run_agentic_routing_evaluation()`).
- **Harder:** Requires maintaining a local wire-protocol adapter (`stark_bridge.py`) because Codex CLI dropped legacy Chat Completions support.
- **Required:** Users must configure `%USERPROFILE%\.codex\config.toml` and run the local loopback bridge.
- **Intentionally Unsupported:** Managing multi-hop `reproducibleai` routing inside Posit Assistant's built-in chat sidebar against custom OpenAI-compatible endpoints.
