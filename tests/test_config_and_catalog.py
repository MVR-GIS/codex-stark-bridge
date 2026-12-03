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


def test_required_model_catalog_fields_contract():
    """Validates the structural contract documented in dev/schemas/model-catalog-json.md."""
    sample_catalog = {
        "models": [
            {
                "slug": "gemini-4-hydrogen-withtools",
                "display_name": "Gemini 4 Hydrogen (STARK)",
                "description": "Recommended default for multi-turn routing and refactoring",
                "default_reasoning_level": "medium",
                "supported_reasoning_levels": [
                    {"effort": "low", "description": "Fast responses with lighter reasoning"},
                    {"effort": "medium", "description": "Balances speed and reasoning depth"},
                ],
                "shell_type": "shell_command",
                "apply_patch_tool_type": "freeform",
                "visibility": "list",
                "supported_in_api": True,
                "priority": 0,
                "support_verbosity": False,
                "truncation_policy": {"mode": "tokens", "limit": 10000},
                "supports_parallel_tool_calls": True,
                "context_window": 1048576,
                "experimental_supported_tools": [],
                "input_modalities": ["text", "image"],
                "base_instructions": "You are Codex, a coding agent running locally against GenAI.mil STARK.",
            }
        ]
    }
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
    for entry in sample_catalog["models"]:
        assert required_keys.issubset(entry.keys())
        assert "base_instructions" in entry or (
            isinstance(entry.get("model_messages"), dict)
            and "instructions_template" in entry["model_messages"]
        )
        assert entry["slug"].endswith("-withtools")
