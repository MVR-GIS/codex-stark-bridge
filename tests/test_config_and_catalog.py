import json
import os
import tomllib
from pathlib import Path

import pytest


REPO_ROOT = Path(__file__).resolve().parent.parent


def test_config_example_toml_schema_and_standard_lane_defaults():
    cfg_path = REPO_ROOT / "config.example.toml"
    assert cfg_path.exists()
    with cfg_path.open("rb") as f:
        cfg = tomllib.load(f)

    assert cfg["model"].endswith("-withtools")
    assert cfg["model_provider"] == "genai-mil-stark"
    assert cfg["sandbox_mode"] == "danger-full-access"
    assert cfg["model_context_window"] == 1048576
    assert "profiles" not in cfg

    stark = cfg["model_providers"]["genai-mil-stark"]
    assert stark["base_url"] == "http://localhost:11435/v1"
    assert stark["env_key"] == "GENAI_API_KEY"
    assert stark["wire_api"] == "responses"
    assert stark["requires_openai_auth"] is False
    assert cfg["model_catalog_json"] == "__STARK_MODELS_PATH__"


def test_required_model_catalog_fields_contract():
    """Validates stark_models.json against the contract in dev/schemas/model-catalog-json.md."""
    catalog_path = REPO_ROOT / "stark_models.json"
    assert catalog_path.exists()
    catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
    models = catalog.get("models")
    assert isinstance(models, list) and len(models) >= 1

    required_keys = {
        "slug",
        "display_name",
        "default_reasoning_level",
        "supported_reasoning_levels",
        "shell_type",
        "visibility",
        "supported_in_api",
        "priority",
        "support_verbosity",
        "truncation_policy",
        "supports_parallel_tool_calls",
        "experimental_supported_tools",
    }
    for entry in models:
        assert required_keys.issubset(entry.keys())
        assert "base_instructions" in entry or (
            isinstance(entry.get("model_messages"), dict)
            and "instructions_template" in entry["model_messages"]
        )
        assert entry["slug"].endswith("-withtools")
        assert entry["context_window"] == 1048576
        assert entry["visibility"] == "list"

    assert models[0]["slug"] == "gemini-4-hydrogen-withtools"
