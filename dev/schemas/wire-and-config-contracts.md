# Wire-Protocol & Configuration Contracts

## 1. Responses API to Chat Completions Translation Contract (`stark_bridge.py`)

### Request Mapping (`POST /v1/responses` -> `POST /v1/chat/completions`)

| Codex Responses Field | Upstream Chat Completions Field | Transformation Rule |
| :--- | :--- | :--- |
| `instructions` | `messages[0]` (`role: "system"`) | Prepended as system message when present. |
| `input` (string) | `messages[]` (`role: "user"`) | Wrapped in a single user message object. |
| `input[].type == "message"` | `messages[]` | Map `role: "developer"` -> `"system"`; join `input_text` / `output_text` / `text` content parts with `\n`. |
| `input[].type` in `("function_call", "custom_tool_call")` | `messages[].tool_calls[]` (`role: "assistant"`) | Coalesce consecutive tool calls onto the preceding assistant message; re-attach cached `extra_content` by `call_id`. |
| `input[].type` in `("function_call_output", "custom_tool_call_output")` | `messages[]` (`role: "tool"` or `"user"`) | Map `call_id` -> `tool_call_id` and stringify `output` -> `content` when `call_id` matches an emitted `function_call`; convert orphan context outputs (e.g., Positron extension `ide_context` without `call_id`) into `role: "user"` context messages so STARK does not reject them with HTTP 400. |
| `tools[].type == "function"` | `tools[].function` | Recursively strip `$schema`, `$id`, `additionalProperties`, and `strict` from `parameters`. |
| `tools[].type` in `("local_shell", "shell")` | `tools[].function` (`name: "shell"`) | Normalize to `{command: string[], workdir?: string}` schema. |
| `tools[].type == "custom"` | `tools[].function` | Normalize to `{input: string}` schema preserving `tool.name`. |

### Required Synthetic SSE Sequence (`stream: true`)

Codex CLI (`v0.173.0+`) requires the following ordered SSE event types before closing the stream:

1. `event: response.created` (`status: "in_progress"`, `output: []`)
2. For each output item (`message` or `function_call`):
   - `event: response.output_item.added` (`status: "in_progress"`)
   - For `message`: `event: response.output_text.delta` followed by `event: response.output_text.done`
   - For `function_call`: `event: response.function_call_arguments.done`
   - `event: response.output_item.done` (`status: "completed"`)
3. `event: response.completed` (`status: "completed"`, full `output[]`, and `usage` token counts)

---

## 2. User Configuration Schema (`%USERPROFILE%\.codex\config.toml`)

- **Scope Rule:** `[model_providers]`, `model_context_window`, `model_auto_compact_token_limit`, and `[projects.'...']` must live in user-level `~/.codex/config.toml` (Codex ignores provider/context overrides in repo-level `.codex/config.toml`).
- **Profile Rule:** Do not use legacy `[profiles.*]` tables in `config.toml` (deprecated in Codex `v0.134.0+`). Switch models via `--model <id>` or separate `~/.codex/<name>.config.toml` files.

```toml
model = "gemini-4-hydrogen-withtools"
model_provider = "genai-mil-stark"
oss_provider = "local-ollama"
model_catalog_json = '__STARK_MODELS_PATH__' # replaced by install-bridge.ps1 with %USERPROFILE%\.codex\stark_models.json

model_context_window = 1048576
model_auto_compact_token_limit = 900000

sandbox_mode = "danger-full-access"
show_raw_agent_reasoning = true

[shell_environment_policy]
inherit = "all"

[projects.'C:\workspace\EMRRP_Floodplain']
trust_level = "trusted"

[model_providers.genai-mil-stark]
name = "GenAI.mil Stark (Local Bridge)"
base_url = "http://localhost:11435/v1"
env_key = "GENAI_API_KEY"
wire_api = "responses"
requires_openai_auth = false
```

---

## 3. STARK Model Catalog Filtering Contract (`GET /v1/models`)

Only select models matching all three predicates:
- `lane == "standard"` (excludes `"assist"` lane models that drop system prompts and tools)
- `capabilities.tools == true`
- `capabilities.chat == true`
