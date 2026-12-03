# Decisions

Use architectural decision records for consequential choices that should remain understandable after the implementation changes.

- Give each ADR a stable identifier.
- Record context, decision, consequences, and status.
- Supersede accepted ADRs with a new ADR instead of rewriting history.

## Index

- [ADR-0001](ADR-0001-use-codex-cli-over-posit-assistant.md): Use OpenAI Codex CLI over Posit Assistant's built-in agent (`accepted`)
- [ADR-0002](ADR-0002-translate-responses-to-chat-completions-via-python-bridge.md): Translate `/v1/responses` to `/v1/chat/completions` via Python bridge (`accepted`)
- [ADR-0003](ADR-0003-install-codex-via-pypi-and-use-windows-schannel.md): Install Codex via PyPI binary and use Windows Schannel TLS (`accepted`)
- [ADR-0004](ADR-0004-restrict-profiles-to-stark-standard-lane-models.md): Restrict Codex profiles to STARK standard-lane models (`accepted`)
- [ADR-0005](ADR-0005-sanitize-tool-schemas-and-cache-thought-signatures.md): Sanitize tool schemas and cache thought signatures (`accepted`)
- [ADR-0006](ADR-0006-gfe-windows-sandbox-and-user-config-toml.md): Use `danger-full-access` sandbox mode and user-level `config.toml` (`accepted`)
- [ADR-0007](ADR-0007-positron-codex-gui-extension-and-model-catalog.md): Support Positron Codex GUI extension via P3M Schannel VSIX install and custom `model_catalog_json` (`proposed`)

