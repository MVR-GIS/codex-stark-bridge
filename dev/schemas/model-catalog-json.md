# Schema Contract: `model_catalog_json` for Codex GUI & `app-server`

- **Target Consumer:** `codex app-server` (`0.171.0-alpha.13.2` bundled in `openai.chatgpt` `26.51120.50957`, and `codex.exe` `0.173.0+`)
- **Config Key:** `model_catalog_json` in `%USERPROFILE%\.codex\config.toml` (must be an absolute filesystem path; `~` and `%USERPROFILE%` are not expanded by `codex.exe`).

## Top-Level Structure

```json
{
  "models": [
    {
      "slug": "gemini-4-hydrogen-withtools",
      "display_name": "Gemini 4 Hydrogen (STARK)",
      "description": "Recommended default for multi-turn routing and refactoring",
      "default_reasoning_level": "medium",
      "supported_reasoning_levels": [
        { "effort": "low", "description": "Fast responses with lighter reasoning" },
        { "effort": "medium", "description": "Balances speed and reasoning depth" },
        { "effort": "high", "description": "Greater reasoning depth for complex problems" }
      ],
      "shell_type": "shell_command",
      "apply_patch_tool_type": "freeform",
      "visibility": "list",
      "supported_in_api": true,
      "priority": 0,
      "support_verbosity": false,
      "truncation_policy": { "mode": "tokens", "limit": 10000 },
      "supports_parallel_tool_calls": true,
      "context_window": 1048576,
      "experimental_supported_tools": [],
      "input_modalities": ["text", "image"],
      "base_instructions": "You are Codex, a coding agent running locally against GenAI.mil STARK."
    }
  ]
}
```

## Required Field Notes (Verified Against `codex app-server`)

- `support_verbosity` (boolean), `truncation_policy` (`{mode, limit}`), `supports_parallel_tool_calls` (boolean), `experimental_supported_tools` (array), and either `base_instructions` or `model_messages.instructions_template` are required by the `codex.exe` parser.
- `visibility`: `"list"` exposes the model in `model/list` (`isDefault: true` is assigned by the catalog/config ordering).
- `apply_patch_tool_type`: `"freeform"` enables the `apply_patch` custom tool (translated by `stark_bridge.py` via `custom_tool_call` / `custom`).
- `shell_type`: `"shell_command"` enables `exec_command` / `write_stdin`.

## Accessible STARK Standard-Lane Models (Verified via `GET https://api.genai.mil/v1/models` on 2026-12-03)

All 7 models below report `lane: "standard"`, `capabilities.chat: true`, `capabilities.tools: true`, `capabilities.vision: true`:

| Model ID | Credit Weights (In / Out) |
| :--- | :--- |
| `gemini-4-hydrogen-withtools` | 1 / 2 |
| `gemini-4-carbon-withtools` | 1 / 2 |
| `gemini-4-neon-withtools` | 1 / 2 |
| `gemini-4-argon-withtools` | 1 / 2 |
| `gemini-3.8-flash-withtools` | 1 / 2 |
| `gemini-3.5-flash-lite-withtools` | 1 / 1 |
| `gemini-3.1-flash-lite-withtools` | 1 / 1 |
