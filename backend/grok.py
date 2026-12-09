import json
import os
import sys

import requests

BASE_URL = "https://api.x.ai/v1"
MODEL = "grok-4.7"


def _extract_text(data):
    output = data.get("output")
    if isinstance(output, list):
        chunks = []
        for item in output:
            if not isinstance(item, dict) or item.get("type") != "message":
                continue
            for part in item.get("content", []):
                if isinstance(part, str):
                    chunks.append(part)
                elif isinstance(part, dict):
                    if part.get("type") in ("output_text", "text"):
                        chunks.append(part.get("text", ""))
        if chunks:
            return "".join(chunks)
    choices = data.get("choices")
    if isinstance(choices, list) and choices:
        content = choices[0].get("message", {}).get("content")
        if isinstance(content, str):
            return content
        if isinstance(content, list):
            return "".join(part.get("text", "") for part in content if isinstance(part, dict))
    return None


def has_api_key():
    key = os.getenv("XAI_API_KEY", "").strip()
    return bool(key) and "your-key-here" not in key and not key.startswith("<")


def call_json(messages, schema, name):
    api_key = os.getenv("XAI_API_KEY", "").strip()
    if not has_api_key():
        return None

    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    variants = [
        ("responses", {
            "model": MODEL,
            "input": messages,
            "temperature": 0.7,
            "text": {"format": {"type": "json_schema", "name": name, "schema": schema, "strict": True}},
        }),
        ("chat", {
            "model": MODEL,
            "messages": messages,
            "temperature": 0.7,
            "response_format": {"type": "json_schema", "json_schema": {"name": name, "schema": schema, "strict": True}},
        }),
        ("chat", {
            "model": MODEL,
            "messages": messages,
            "temperature": 0.7,
            "response_format": {"type": "json_object"},
        }),
    ]

    for kind, payload in variants:
        url = f"{BASE_URL}/responses" if kind == "responses" else f"{BASE_URL}/chat/completions"
        try:
            response = requests.post(url, headers=headers, json=payload, timeout=(10, 120))
        except requests.RequestException as error:
            print(f"[grok] request failed: {error}", file=sys.stderr)
            return None

        if response.status_code in (401, 403, 429) or "api key" in response.text.lower():
            print(f"[grok] authentication or rate issue, status {response.status_code}", file=sys.stderr)
            return None
        if response.status_code >= 400:
            print(f"[grok] {kind} rejected request, status {response.status_code}", file=sys.stderr)
            continue

        try:
            text = _extract_text(response.json())
        except ValueError:
            continue
        if not text:
            continue
        text = text.strip()
        if text.startswith("```"):
            text = text.strip("`").removeprefix("json").strip()
        try:
            return json.loads(text)
        except ValueError as error:
            print(f"[grok] invalid JSON: {error}", file=sys.stderr)
            continue

    return None
