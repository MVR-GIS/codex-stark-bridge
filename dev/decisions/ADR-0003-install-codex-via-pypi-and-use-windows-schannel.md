# ADR-0003: Install Codex CLI via PyPI Binary (`openai-codex-cli-bin`) and Rely on Windows Schannel TLS

- Status: accepted
- Date: 2026-12-02

## Context

On USACE GFE NIPR machines, TLS inspection relies on DoD Root CA certificates provisioned in the Windows Certificate Store. Installing Codex CLI via `npm install -g @openai/codex` routes package downloads and runtime wrappers through Node.js's bundled OpenSSL store, which rejects DoD certificates unless users manually extract and maintain a multi-megabyte DoD Root CA `.pem` bundle (`NODE_EXTRA_CA_CERTS`). Furthermore, global `npm` shims in `%APPDATA%\npm` can shadow newer Conda-installed binaries on `PATH`.

## Decision

Distribute and install Codex CLI via the official PyPI precompiled binary package (`pip install openai-codex-cli-bin`) inside an approved Conda environment (e.g., `arcgispro-py3-clone`), copying `codex.exe` from `Lib\site-packages\codex_cli_bin\bin\codex.exe` into `$env:CONDA_PREFIX\Scripts\codex.exe`. Both the compiled Rust `codex.exe` binary and Python's `ssl.create_default_context()` use native Windows Schannel / OS certificate store verification.

## Consequences

- **Easier:** Eliminates manual DoD Root CA `.pem` extraction, `SSL_CERT_FILE` / `NODE_EXTRA_CA_CERTS` environment variables, and Node.js runtime dependencies.
- **Harder:** Upgrading Codex CLI requires re-running `pip install --upgrade openai-codex-cli-bin` and re-copying `codex.exe` into `Scripts\`.
- **Required:** Users must activate their Conda environment (or invoke the Conda `Scripts\codex.exe` path) so it takes precedence over any legacy `npm` shim.
- **Intentionally Unsupported:** `npm`-based installation workflows on GFE NIPR workstations.
