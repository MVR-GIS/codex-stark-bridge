# ADR-0006: Use `danger-full-access` Sandbox Mode and User-Level `config.toml` Provider Settings on GFE Windows

- Status: accepted
- Date: 2026-12-02

## Context

Testing Codex CLI `v0.173.0` on GFE Windows workstations exposed three platform-specific behaviors:
1. Default `read-only` or Restricted Token sandboxes block Codex from spawning `powershell.exe`, `cmd.exe`, and `rg.exe` under GFE endpoint security policies.
2. Codex `v0.134.0+` deprecated inline `[profiles.*]` tables in `config.toml` and ignores `[model_providers]` or `model_context_window` overrides placed inside repository-level `.codex/config.toml` files.
3. IPv4 literal URLs (`http://127.0.0`) are vulnerable to clipboard/browser sanitization truncation on managed endpoints, whereas `http://localhost:11435/v1` passes intact.

## Decision

1. Store all `[model_providers]`, `model_context_window = 1048576`, `model_auto_compact_token_limit = 900000`, `[projects.'...'] trust_level = "trusted"`, and `[shell_environment_policy] inherit = "all"` settings in the user-level `%USERPROFILE%\.codex\config.toml` without legacy `[profiles.*]` tables.
2. Set `sandbox_mode = "danger-full-access"` (paired with interactive approvals when desired) so child processes run under the user's standard GFE security token.
3. Configure `base_url = "http://localhost:11435/v1"` using `localhost` rather than `127.0.0.1`.

## Consequences

- **Easier:** `exec_command` runs `PowerShell`, `Rscript`, `python`, and `git` without Windows Restricted Token failures, and configuration loads with zero deprecation warnings.
- **Harder:** Disabling Codex's OS-level sandbox means file writes and shell commands rely on the user's standard Windows permissions and interactive approval prompts rather than an AppContainer boundary.
- **Required:** Users must explicitly trust workspace roots (`[projects.'<path>'] trust_level = "trusted"`) and switch models via `--model <id>` or separate `~/.codex/<name>.config.toml` files rather than inline `[profiles.*]` blocks.
- **Intentionally Unsupported:** Legacy `[profiles.*]` blocks inside `config.toml` and Windows Restricted Token sandboxing on GFE endpoints.
