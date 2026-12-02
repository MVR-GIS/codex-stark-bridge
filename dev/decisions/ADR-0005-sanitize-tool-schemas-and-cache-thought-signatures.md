# ADR-0005: Sanitize Tool Schemas and Cache Gemini `thought_signature` Metadata Across Turns

- Status: accepted
- Date: 2026-12-02

## Context

During live multi-turn testing with `gemini-3.8-flash-withtools` and `gemini-4-hydrogen-withtools`, two upstream Gemini incompatibilities surfaced:
1. Codex CLI sends non-standard Responses API tool types (`local_shell`/`shell`, `custom` tools like `apply_patch`) and JSON Schema keywords (`$schema`, `$id`, `additionalProperties`, `strict`) that cause upstream Gemini validation errors unless normalized.
2. Upstream Gemini responses attach cryptographic reasoning metadata (`extra_content.google.thought_signature`) to assistant `tool_calls`. Stripping `extra_content` when reconstructing multi-turn chat history degrades multi-step reasoning continuity across tool executions.

## Decision

In `stark_bridge.py`:
1. Map Codex `shell`/`local_shell` and `custom` tools into standard OpenAI `function` tool schemas and recursively strip `$schema`, `$id`, `additionalProperties`, and `strict` from parameter schemas.
2. Maintain an in-memory `EXTRA_CONTENT_BY_CALL_ID` dictionary keyed by `call_id` that captures `tool_calls[].extra_content` on every upstream response and re-attaches it when rebuilding assistant `tool_calls` in subsequent turns.

## Consequences

- **Easier:** Multi-turn tool chains (`exec_command` -> `function_call_output` -> synthesis) execute cleanly across both Gemini 3.8 and Gemini 4 models without schema rejections or lost reasoning state.
- **Harder:** The bridge is stateful in memory for the lifetime of a session (`EXTRA_CONTENT_BY_CALL_ID`), though lost cache entries on bridge restart only affect in-flight multi-turn threads.
- **Required:** Any refactoring of `convert_responses_to_chat` or `build_response_object` must preserve `call_id` matching between `function_call` items and cached `extra_content`.
