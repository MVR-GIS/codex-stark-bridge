import json
import ssl
import subprocess
import threading
import time
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

import stark_bridge


class _StubUpstreamHandler(BaseHTTPRequestHandler):
    """Minimal in-memory upstream /v1/chat/completions mock for end-to-end HTTP/SSE bridge tests."""

    last_request_body = None
    last_headers = None
    canned_response = None

    def log_message(self, format, *args):
        pass

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        _StubUpstreamHandler.last_request_body = json.loads(
            self.rfile.read(length).decode("utf-8")
        )
        _StubUpstreamHandler.last_headers = dict(self.headers)
        body = json.dumps(_StubUpstreamHandler.canned_response).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


@pytest.fixture
def live_mock_bridge(monkeypatch):
    """Starts stark_bridge.BridgeHandler wired to a local mock upstream /v1/chat/completions server."""
    stark_bridge.EXTRA_CONTENT_BY_CALL_ID.clear()

    upstream_srv = ThreadingHTTPServer(("127.0.0.1", 0), _StubUpstreamHandler)
    upstream_port = upstream_srv.server_address[1]
    threading.Thread(target=upstream_srv.serve_forever, daemon=True).start()

    monkeypatch.setattr(
        stark_bridge,
        "UPSTREAM_URL",
        f"http://127.0.0.1:{upstream_port}/v1/chat/completions",
    )
    monkeypatch.setenv("GENAI_API_KEY", "test-fake-key")

    bridge_srv = ThreadingHTTPServer(("127.0.0.1", 0), stark_bridge.BridgeHandler)
    bridge_port = bridge_srv.server_address[1]
    threading.Thread(target=bridge_srv.serve_forever, daemon=True).start()

    try:
        yield f"http://127.0.0.1:{bridge_port}/v1", _StubUpstreamHandler
    finally:
        bridge_srv.shutdown()
        bridge_srv.server_close()
        upstream_srv.shutdown()
        upstream_srv.server_close()


def test_sanitize_schema_strips_gemini_unsupported_keywords():
    raw = {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "$id": "tool-1",
        "type": "object",
        "additionalProperties": False,
        "strict": True,
        "properties": {
            "nested": {
                "type": "object",
                "additionalProperties": False,
                "properties": {"x": {"type": "string", "$id": "inner"}},
            }
        },
        "items": [{"type": "string", "strict": True}],
    }
    cleaned = stark_bridge.sanitize_schema(raw)
    assert "$schema" not in cleaned
    assert "$id" not in cleaned
    assert "additionalProperties" not in cleaned
    assert "strict" not in cleaned
    assert "additionalProperties" not in cleaned["properties"]["nested"]
    assert "$id" not in cleaned["properties"]["nested"]["properties"]["x"]
    assert "strict" not in cleaned["items"][0]


def test_convert_responses_to_chat_maps_tools_roles_and_thought_signatures():
    stark_bridge.EXTRA_CONTENT_BY_CALL_ID.clear()
    stark_bridge.EXTRA_CONTENT_BY_CALL_ID["call_1"] = {
        "google": {"thought_signature": "sig_abc123"}
    }

    payload = {
        "model": "gemini-4-hydrogen-withtools",
        "instructions": "Top-level system instructions",
        "input": [
            {
                "type": "message",
                "role": "developer",
                "content": [{"type": "input_text", "text": "Dev policy"}],
            },
            {
                "type": "message",
                "role": "user",
                "content": [{"type": "input_text", "text": "List files"}],
            },
            {
                "type": "function_call",
                "call_id": "call_1",
                "name": "exec_command",
                "arguments": '{"cmd":"dir"}',
            },
            {
                "type": "custom_tool_call",
                "call_id": "call_2",
                "name": "apply_patch",
                "input": "*** Begin Patch\n*** End Patch",
            },
            {
                "type": "function_call_output",
                "call_id": "call_1",
                "output": "file1.py",
            },
            {
                "type": "custom_tool_call_output",
                "call_id": "call_2",
                "output": "patched",
            },
        ],
        "tools": [
            {
                "type": "function",
                "name": "exec_command",
                "parameters": {
                    "type": "object",
                    "additionalProperties": False,
                    "properties": {"cmd": {"type": "string"}},
                },
            },
            {"type": "local_shell"},
            {"type": "custom", "name": "apply_patch", "description": "Patch files"},
        ],
    }

    chat_req = stark_bridge.convert_responses_to_chat(payload)
    assert chat_req["model"] == "gemini-4-hydrogen-withtools"
    assert chat_req["stream"] is False

    msgs = chat_req["messages"]
    assert msgs[0] == {"role": "system", "content": "Top-level system instructions"}
    assert msgs[1] == {"role": "system", "content": "Dev policy"}
    assert msgs[2] == {"role": "user", "content": "List files"}

    # Consecutive tool calls coalesce into a single assistant message with cached extra_content
    assert msgs[3]["role"] == "assistant"
    assert len(msgs[3]["tool_calls"]) == 2
    assert msgs[3]["tool_calls"][0]["extra_content"] == {
        "google": {"thought_signature": "sig_abc123"}
    }
    assert msgs[3]["tool_calls"][1]["function"]["name"] == "apply_patch"
    assert msgs[4] == {"role": "tool", "tool_call_id": "call_1", "content": "file1.py"}
    assert msgs[5] == {"role": "tool", "tool_call_id": "call_2", "content": "patched"}

    tool_names = [t["function"]["name"] for t in chat_req["tools"]]
    assert tool_names == ["exec_command", "shell", "apply_patch"]
    assert "additionalProperties" not in chat_req["tools"][0]["function"]["parameters"]


def test_convert_responses_to_chat_maps_orphan_ide_context_to_user_message():
    payload = {
        "model": "gemini-4-hydrogen-withtools",
        "instructions": "You are Codex.",
        "input": [
            {
                "type": "function_call_output",
                "id": "fco_1",
                "name": "ide_context",
                "namespace": "agent",
                "output": "# Context from my IDE setup:\n\n## Active file: stark_bridge.py\n",
            },
            {
                "type": "message",
                "role": "user",
                "content": [{"type": "input_text", "text": "Summarize this workspace."}],
            },
        ],
    }

    chat_req = stark_bridge.convert_responses_to_chat(payload)
    msgs = chat_req["messages"]
    assert msgs[0] == {"role": "system", "content": "You are Codex."}
    assert msgs[1]["role"] == "user"
    assert "Active file: stark_bridge.py" in msgs[1]["content"]
    assert all(m.get("role") != "tool" for m in msgs)
    assert msgs[2] == {"role": "user", "content": "Summarize this workspace."}


def test_build_response_object_caches_thought_signature_and_builds_output():
    stark_bridge.EXTRA_CONTENT_BY_CALL_ID.clear()
    chat_resp = {
        "choices": [
            {
                "message": {
                    "content": "Running command.",
                    "tool_calls": [
                        {
                            "id": "call_xyz",
                            "extra_content": {"google": {"thought_signature": "ts_999"}},
                            "function": {"name": "exec_command", "arguments": '{"cmd":"ls"}'},
                        }
                    ],
                }
            }
        ],
        "usage": {"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15},
    }

    resp = stark_bridge.build_response_object("resp_1", "gemini-4-hydrogen-withtools", chat_resp)
    assert resp["status"] == "completed"
    assert resp["output"][0]["type"] == "message"
    assert resp["output"][1]["type"] == "function_call"
    assert resp["output"][1]["call_id"] == "call_xyz"
    assert stark_bridge.EXTRA_CONTENT_BY_CALL_ID["call_xyz"] == {
        "google": {"thought_signature": "ts_999"}
    }


def test_http_bridge_sse_sequence_and_non_streaming(live_mock_bridge):
    base_url, upstream = live_mock_bridge
    upstream.canned_response = {
        "choices": [
            {
                "message": {
                    "content": "OK",
                    "tool_calls": [
                        {
                            "id": "call_sse_1",
                            "extra_content": {"google": {"thought_signature": "sig_sse"}},
                            "function": {"name": "exec_command", "arguments": '{"cmd":"echo hi"}'},
                        }
                    ],
                }
            }
        ],
        "usage": {"prompt_tokens": 12, "completion_tokens": 3, "total_tokens": 15},
    }

    # 1. Non-streaming /responses
    req = urllib.request.Request(
        f"{base_url}/responses",
        data=json.dumps({"model": "gemini-4-hydrogen-withtools", "input": "ping", "stream": False}).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=5) as r:
        assert r.status == 200
        body = json.loads(r.read().decode("utf-8"))
        assert body["status"] == "completed"
        assert body["usage"]["total_tokens"] == 15

    # 2. Streaming SSE /responses must emit ordered events ending in response.completed
    req_stream = urllib.request.Request(
        f"{base_url}/responses",
        data=json.dumps({"model": "gemini-4-hydrogen-withtools", "input": "ping", "stream": True}).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req_stream, timeout=5) as r:
        raw_sse = r.read().decode("utf-8")

    events = [
        line.split("event: ", 1)[1].strip()
        for line in raw_sse.splitlines()
        if line.startswith("event: ")
    ]
    assert events[0] == "response.created"
    assert "response.output_text.delta" in events
    assert "response.output_text.done" in events
    assert "response.function_call_arguments.done" in events
    assert events[-1] == "response.completed"
    assert stark_bridge.EXTRA_CONTENT_BY_CALL_ID["call_sse_1"] == {
        "google": {"thought_signature": "sig_sse"}
    }
