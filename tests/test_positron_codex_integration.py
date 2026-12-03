import json
import os
import shutil
import socket
import ssl
import subprocess
import urllib.request
from pathlib import Path

import pytest


def _find_positron_cmd():
    for candidate in [
        Path.home() / "AppData/Local/Programs/Positron/bin/positron.cmd",
        Path("C:/Program Files/Positron/bin/positron.cmd"),
    ]:
        if candidate.exists():
            return str(candidate)
    return shutil.which("positron.cmd") or shutil.which("positron")


def _find_bundled_codex_exe():
    ext_root = Path.home() / ".positron/extensions"
    if not ext_root.exists():
        return None
    matches = sorted(ext_root.glob("openai.chatgpt-*/bin/windows-x86_64/codex.exe"))
    return str(matches[-1]) if matches else None


def _run_app_server(codex_exe, requests, extra_args=None, timeout=30):
    cmd = [codex_exe, "app-server"] + (extra_args or [])
    proc = subprocess.Popen(
        cmd,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
    )
    try:
        for req in requests:
            proc.stdin.write(json.dumps(req) + "\n")
        proc.stdin.flush()

        target_ids = {r["id"] for r in requests if "id" in r}
        responses = {}
        deadline = 60
        for _ in range(deadline):
            line = proc.stdout.readline()
            if not line:
                break
            obj = json.loads(line)
            if obj.get("id") in target_ids:
                responses[obj["id"]] = obj
                if len(responses) == len(target_ids):
                    break
        return responses, proc.stderr.read() if proc.poll() is not None else ""
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()


@pytest.mark.integration
def test_positron_codex_extension_installed():
    positron_cmd = _find_positron_cmd()
    if not positron_cmd:
        pytest.skip("Positron CLI not found on this machine")

    res = subprocess.run(
        [positron_cmd, "--list-extensions", "--show-versions"],
        capture_output=True,
        text=True,
        timeout=20,
    )
    assert res.returncode == 0
    lines = res.stdout.splitlines()
    assert any(l.startswith("openai.chatgpt@") for l in lines), f"openai.chatgpt missing: {lines}"
    assert any(l.startswith("openai.codex-audio@") for l in lines), f"openai.codex-audio missing: {lines}"


@pytest.mark.integration
def test_bundled_codex_app_server_skips_openai_auth():
    codex_exe = _find_bundled_codex_exe()
    if not codex_exe:
        pytest.skip("Bundled codex.exe from openai.chatgpt extension not found")

    responses, stderr = _run_app_server(
        codex_exe,
        [
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "initialize",
                "params": {
                    "clientInfo": {"name": "pytest-harness", "version": "0.1.0"},
                    "capabilities": {"experimentalApi": True},
                },
            },
            {"jsonrpc": "2.0", "id": 2, "method": "account/read", "params": {"refreshToken": False}},
            {"jsonrpc": "2.0", "id": 3, "method": "modelProvider/list", "params": {}},
        ],
    )
    assert 1 in responses, f"Missing initialize response; stderr={stderr}"
    assert 2 in responses
    assert responses[2]["result"]["requiresOpenaiAuth"] is False
    providers = {p["id"] for p in responses[3]["result"]["data"]}
    assert "genai-mil-stark" in providers


@pytest.mark.integration
def test_bundled_codex_app_server_model_catalog_json_override(tmp_path):
    codex_exe = _find_bundled_codex_exe()
    if not codex_exe:
        pytest.skip("Bundled codex.exe from openai.chatgpt extension not found")

    catalog_file = tmp_path / "stark_models.json"
    catalog_file.write_text(
        json.dumps(
            {
                "models": [
                    {
                        "slug": "gemini-4-hydrogen-withtools",
                        "display_name": "Gemini 4 Hydrogen (STARK)",
                        "description": "STARK default",
                        "default_reasoning_level": "medium",
                        "supported_reasoning_levels": [
                            {"effort": "low", "description": "Low"},
                            {"effort": "medium", "description": "Medium"},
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
                        "base_instructions": "You are Codex running locally against STARK.",
                    }
                ]
            }
        ),
        encoding="utf-8",
    )

    responses, stderr = _run_app_server(
        codex_exe,
        [
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "initialize",
                "params": {
                    "clientInfo": {"name": "pytest-harness", "version": "0.1.0"},
                    "capabilities": {"experimentalApi": True},
                },
            },
            {
                "jsonrpc": "2.0",
                "id": 2,
                "method": "model/list",
                "params": {"modelProvider": "genai-mil-stark", "includeHidden": True},
            },
        ],
        extra_args=["-c", f"model_catalog_json={json.dumps(str(catalog_file))}"],
    )
    assert 2 in responses, f"model/list failed; stderr={stderr}"
    models = responses[2]["result"]["data"]
    assert [m["model"] for m in models] == ["gemini-4-hydrogen-withtools"]
    assert models[0]["isDefault"] is True


@pytest.mark.integration
@pytest.mark.network
def test_p3m_gallery_serves_openai_chatgpt_win32_vsix_via_schannel():
    ctx = ssl.create_default_context()
    req = urllib.request.Request(
        "https://p3m.dev/openvsx/latest/vscode/gallery/extensionquery",
        data=json.dumps(
            {
                "filters": [{"criteria": [{"filterType": 7, "value": "openai.chatgpt"}]}],
                "flags": 0x1 | 0x2 | 0x4 | 0x10,
            }
        ).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json;api-version=3.0-preview.1",
            "User-Agent": "Positron/2026.11.1",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, context=ctx, timeout=20) as r:
        assert r.status == 200
        data = json.loads(r.read().decode("utf-8"))

    versions = data["results"][0]["extensions"][0]["versions"]
    win_versions = [v for v in versions if v.get("targetPlatform") == "win32-x64"]
    assert win_versions, "No win32-x64 build found for openai.chatgpt on P3M"


@pytest.mark.integration
@pytest.mark.network
@pytest.mark.stark
def test_stark_models_endpoint_lists_standard_lane_withtools():
    api_key = os.environ.get("GENAI_API_KEY", "")
    if not api_key:
        pytest.skip("GENAI_API_KEY not set")

    ctx = ssl.create_default_context()
    req = urllib.request.Request(
        "https://api.genai.mil/v1/models",
        headers={"Authorization": f"Bearer {api_key}"},
    )
    with urllib.request.urlopen(req, context=ctx, timeout=15) as r:
        assert r.status == 200
        data = json.loads(r.read().decode("utf-8"))

    eligible = [
        m["id"]
        for m in data.get("data", [])
        if m.get("lane") == "standard"
        and m.get("capabilities", {}).get("tools") is True
        and m.get("capabilities", {}).get("chat") is True
    ]
    assert "gemini-4-hydrogen-withtools" in eligible


@pytest.mark.integration
@pytest.mark.stark
def test_live_bridge_app_server_turn_with_command_execution():
    codex_exe = _find_bundled_codex_exe()
    if not codex_exe:
        pytest.skip("Bundled codex.exe not found")

    sock = socket.socket()
    try:
        sock.connect(("127.0.0.1", 11435))
    except OSError:
        pytest.skip("Local stark_bridge.py is not listening on 127.0.0.1:11435")
    finally:
        sock.close()

    proc = subprocess.Popen(
        [codex_exe, "app-server"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
    )
    try:
        def send(msg):
            proc.stdin.write(json.dumps(msg) + "\n")
            proc.stdin.flush()

        send(
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "initialize",
                "params": {
                    "clientInfo": {"name": "pytest-e2e", "version": "0.1.0"},
                    "capabilities": {"experimentalApi": True},
                },
            }
        )
        send(
            {
                "jsonrpc": "2.0",
                "id": 2,
                "method": "thread/start",
                "params": {
                    "cwd": str(Path(__file__).resolve().parent.parent),
                    "approvalPolicy": "never",
                    "sandbox": "danger-full-access",
                },
            }
        )
        thread_id = None
        for _ in range(20):
            obj = json.loads(proc.stdout.readline())
            if obj.get("id") == 2:
                thread_id = obj["result"]["thread"]["id"]
                break
        assert thread_id

        send(
            {
                "jsonrpc": "2.0",
                "id": 3,
                "method": "turn/start",
                "params": {
                    "threadId": thread_id,
                    "input": [
                        {
                            "type": "text",
                            "text": "Run a shell command to print OK and reply with OK.",
                        }
                    ],
                },
            }
        )
        saw_command = False
        turn_status = None
        for _ in range(60):
            line = proc.stdout.readline()
            if not line:
                break
            obj = json.loads(line)
            if obj.get("method") == "item/completed":
                if obj["params"]["item"].get("type") == "commandExecution":
                    saw_command = True
            elif obj.get("method") == "turn/completed":
                turn_status = obj["params"]["turn"]["status"]
                break
        assert turn_status == "completed"
        assert saw_command
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
