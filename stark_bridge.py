import json
import os
import ssl
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

UPSTREAM_URL = "https://" + "api.genai.mil/v1/chat/completions"
API_KEY_ENV = "GENAI_API_KEY"
HOST = "127.0.0.1"
PORT = 11435
EXTRA_CONTENT_BY_CALL_ID = {}


def sanitize_schema(obj):
    if isinstance(obj, list):
        return [sanitize_schema(x) for x in obj]
    if not isinstance(obj, dict):
        return obj
    cleaned = {}
    for k, v in obj.items():
        if k in ("$schema", "$id", "additionalProperties", "strict"):
            continue
        cleaned[k] = sanitize_schema(v)
    return cleaned


def convert_responses_to_chat(payload: dict) -> dict:
    messages = []
    if payload.get("instructions"):
        messages.append({"role": "system", "content": payload["instructions"]})

    raw_input = payload.get("input", [])
    if isinstance(raw_input, str):
        messages.append({"role": "user", "content": raw_input})
    elif isinstance(raw_input, list):
        seen_call_ids = set()
        for item in raw_input:
            if not isinstance(item, dict):
                continue
            item_type = item.get("type", "message")
            if item_type == "message":
                role = item.get("role", "user")
                if role == "developer":
                    role = "system"
                content = item.get("content", "")
                if isinstance(content, list):
                    parts = []
                    for part in content:
                        if isinstance(part, dict) and part.get("type") in ("input_text", "output_text", "text"):
                            parts.append(part.get("text", ""))
                        elif isinstance(part, str):
                            parts.append(part)
                    content = "\n".join(parts)
                messages.append({"role": role, "content": content})
            elif item_type in ("function_call", "custom_tool_call"):
                call_id = item.get("call_id") or item.get("id") or f"call_{int(time.time()*1000)}"
                seen_call_ids.add(call_id)
                args = item.get("arguments") or item.get("input") or "{}"
                if not isinstance(args, str):
                    args = json.dumps(args)
                tc = {
                    "id": call_id,
                    "type": "function",
                    "function": {"name": item.get("name", ""), "arguments": args},
                }
                if call_id in EXTRA_CONTENT_BY_CALL_ID:
                    tc["extra_content"] = EXTRA_CONTENT_BY_CALL_ID[call_id]
                if messages and messages[-1].get("role") == "assistant" and "tool_calls" in messages[-1]:
                    messages[-1]["tool_calls"].append(tc)
                else:
                    messages.append({"role": "assistant", "content": None, "tool_calls": [tc]})
            elif item_type in ("function_call_output", "custom_tool_call_output"):
                call_id = item.get("call_id") or ""
                output_text = str(item.get("output", ""))
                if call_id and call_id in seen_call_ids:
                    messages.append({"role": "tool", "tool_call_id": call_id, "content": output_text})
                else:
                    # Extension-injected context items (e.g., ide_context) arrive as
                    # function_call_output without a preceding call_id/function_call;
                    # STARK/Gemini rejects orphan role="tool" messages with HTTP 400.
                    label = item.get("name") or "context"
                    messages.append({"role": "user", "content": f"[{label}]\n{output_text}"})
    chat_req = {
        "model": payload.get("model", "gemini-4-hydrogen-withtools"),
        "messages": messages,
        "stream": False,
    }

    if payload.get("tools"):
        chat_tools = []
        for tool in payload["tools"]:
            ttype = tool.get("type")
            if ttype == "function":
                fn = tool.get("function", tool)
                params = sanitize_schema(fn.get("parameters", {"type": "object", "properties": {}}))
                chat_tools.append({
                    "type": "function",
                    "function": {
                        "name": fn.get("name"),
                        "description": fn.get("description", ""),
                        "parameters": params,
                    },
                })
            elif ttype in ("local_shell", "shell"):
                chat_tools.append({
                    "type": "function",
                    "function": {
                        "name": "shell",
                        "description": "Execute a shell command in the workspace.",
                        "parameters": {
                            "type": "object",
                            "properties": {
                                "command": {"type": "array", "items": {"type": "string"}},
                                "workdir": {"type": "string"},
                            },
                            "required": ["command"],
                        },
                    },
                })
            elif ttype == "custom":
                chat_tools.append({
                    "type": "function",
                    "function": {
                        "name": tool.get("name", "custom_tool"),
                        "description": tool.get("description", "Custom tool"),
                        "parameters": {
                            "type": "object",
                            "properties": {"input": {"type": "string"}},
                            "required": ["input"],
                        },
                    },
                })
        if chat_tools:
            chat_req["tools"] = chat_tools

    return chat_req


def build_response_object(resp_id: str, model: str, chat_resp: dict) -> dict:
    choice = (chat_resp.get("choices") or [{}])[0]
    msg = choice.get("message") or {}
    usage = chat_resp.get("usage") or {}
    output_items = []

    text_content = msg.get("content")
    if text_content:
        output_items.append({
            "id": f"msg_{resp_id}",
            "type": "message",
            "role": "assistant",
            "status": "completed",
            "content": [{"type": "output_text", "text": text_content, "annotations": []}],
        })

    for tc in msg.get("tool_calls") or []:
        fn = tc.get("function") or {}
        call_id = tc.get("id") or f"call_{int(time.time() * 1000)}"
        if tc.get("extra_content"):
            EXTRA_CONTENT_BY_CALL_ID[call_id] = tc["extra_content"]
        output_items.append({
            "id": f"fc_{call_id}",
            "type": "function_call",
            "status": "completed",
            "call_id": call_id,
            "name": fn.get("name", ""),
            "arguments": fn.get("arguments", "{}"),
        })

    return {
        "id": resp_id,
        "object": "response",
        "created_at": int(time.time()),
        "status": "completed",
        "model": model,
        "output": output_items,
        "usage": {
            "input_tokens": usage.get("prompt_tokens", 0),
            "output_tokens": usage.get("completion_tokens", 0),
            "total_tokens": usage.get("total_tokens", 0),
        },
    }

class BridgeHandler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass

    def do_POST(self):
        if not self.path.endswith("/responses"):
            self.send_error(404, "Not Found")
            return

        length = int(self.headers.get("Content-Length", 0))
        req_data = json.loads(self.rfile.read(length).decode("utf-8"))
        stream = bool(req_data.get("stream", False))
        model = req_data.get("model", "gemini-4-hydrogen-withtools")
        tool_names = [t.get("name") or t.get("type") for t in req_data.get("tools", [])]
        print(f"--> /responses | model={model} | tools={tool_names}")

        api_key = os.environ.get(API_KEY_ENV, "")
        auth_header = self.headers.get("Authorization") or f"Bearer {api_key}"
        chat_payload = json.dumps(convert_responses_to_chat(req_data)).encode("utf-8")
        upstream_req = urllib.request.Request(
            UPSTREAM_URL,
            data=chat_payload,
            headers={"Authorization": auth_header, "Content-Type": "application/json"},
            method="POST",
        )

        ctx = ssl.create_default_context()
        try:
            with urllib.request.urlopen(upstream_req, context=ctx, timeout=240) as resp:
                raw_resp = resp.read().decode("utf-8", errors="replace").strip()
        except urllib.error.HTTPError as e:
            err_body = e.read().decode("utf-8", errors="replace")
            print(f"<-- Upstream HTTP {e.code}: {err_body}")
            self.send_response(e.code)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(err_body.encode("utf-8"))
            return

        print(f"<-- Raw repr: {repr(raw_resp[:400])}")
        brace_idx = raw_resp.find("{")
        if brace_idx != -1 and "data:" not in raw_resp[:brace_idx + 10]:
            chat_resp = json.loads(raw_resp[brace_idx:])
        else:
            text_parts = []
            tool_map = {}
            usage = {}
            for line in raw_resp.splitlines():
                line = line.strip()
                if not line.startswith("data:") or line == "data: [DONE]":
                    continue
                chunk = json.loads(line[5:].strip())
                if chunk.get("usage"):
                    usage = chunk["usage"]
                for ch in chunk.get("choices") or []:
                    delta = ch.get("delta") or ch.get("message") or {}
                    if delta.get("content"):
                        text_parts.append(delta["content"])
                    for tc in delta.get("tool_calls") or []:
                        idx = tc.get("index", 0)
                        entry = tool_map.setdefault(idx, {"id": "", "type": "function", "function": {"name": "", "arguments": ""}})
                        if tc.get("id"):
                            entry["id"] = tc["id"]
                        fn = tc.get("function") or {}
                        if fn.get("name"):
                            entry["function"]["name"] += fn["name"]
                        if fn.get("arguments"):
                            entry["function"]["arguments"] += fn["arguments"]
            msg = {"role": "assistant", "content": "".join(text_parts) or None}
            if tool_map:
                msg["tool_calls"] = [tool_map[k] for k in sorted(tool_map)]
            chat_resp = {"choices": [{"message": msg}], "usage": usage}

        print(f"<-- Parsed: {json.dumps(chat_resp)[:400]}")

        resp_id = f"resp_{int(time.time() * 1000)}"
        response_obj = build_response_object(resp_id, model, chat_resp)

        if not stream:
            out = json.dumps(response_obj).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(out)))
            self.end_headers()
            self.wfile.write(out)
            return

        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream; charset=utf-8")
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()

        def send_event(event_type: str, data: dict):
            frame = f"event: {event_type}\ndata: {json.dumps(data)}\n\n".encode("utf-8")
            self.wfile.write(frame)
            self.wfile.flush()

        created_obj = dict(response_obj, status="in_progress", output=[])
        send_event("response.created", {"type": "response.created", "response": created_obj})

        for idx, item in enumerate(response_obj["output"]):
            item_added = dict(item, status="in_progress")
            if item["type"] == "message":
                item_added["content"] = []
            send_event("response.output_item.added", {"type": "response.output_item.added", "output_index": idx, "item": item_added})
            if item["type"] == "message":
                text = item["content"][0]["text"]
                send_event("response.output_text.delta", {"type": "response.output_text.delta", "item_id": item["id"], "output_index": idx, "content_index": 0, "delta": text})
                send_event("response.output_text.done", {"type": "response.output_text.done", "item_id": item["id"], "output_index": idx, "content_index": 0, "text": text})
            elif item["type"] == "function_call":
                send_event("response.function_call_arguments.done", {"type": "response.function_call_arguments.done", "item_id": item["id"], "output_index": idx, "call_id": item["call_id"], "arguments": item["arguments"]})
            send_event("response.output_item.done", {"type": "response.output_item.done", "output_index": idx, "item": item})

        send_event("response.completed", {"type": "response.completed", "response": response_obj})


if __name__ == "__main__":
    server = ThreadingHTTPServer((HOST, PORT), BridgeHandler)
    print(f"Stark Responses->Chat bridge listening on http://{HOST}:{PORT}/v1")
    server.serve_forever()
