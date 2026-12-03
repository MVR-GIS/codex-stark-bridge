# Testing Workflow (`pytest`)

## Trigger

Run tests before committing changes, after modifying `stark_bridge.py` or `config.example.toml`, or when validating a Positron / GFE NIPR workstation setup.

## Fast Offline Unit & Contract Suite (Default)

Runs translation logic, schema sanitization, `thought_signature` caching, end-to-end local HTTP/SSE mock framing, and `config.example.toml` / `model_catalog_json` contract assertions with zero external network or STARK credit usage:

```powershell
pytest
```

(`pytest.ini` sets `addopts = -v --strict-markers -m "not integration"` by default.)

## Integration & Live Environment Checks

- **Local Positron + `app-server` checks (no network or STARK credits):**

  ```powershell
  pytest -m "integration and not network and not stark"
  ```

- **Full workstation + P3M Schannel + live STARK end-to-end check (requires active `stark_bridge.py` on port `11435` and `GENAI_API_KEY`):**

  ```powershell
  pytest -m ""
  ```

## Outputs & Maintenance

- Test configuration: `pytest.ini`
- Unit & HTTP/SSE mock bridge tests: `tests/test_stark_bridge.py`
- Config & catalog schema tests: `tests/test_config_and_catalog.py`
- Positron extension, `app-server`, P3M, and STARK integration tests: `tests/test_positron_codex_integration.py`
