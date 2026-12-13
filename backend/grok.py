import json
import os
import re
import sys
import time

import requests

BASE_URL = os.getenv("XAI_BASE_URL", "https://api.x.ai/v1").rstrip("/")
MODEL = os.getenv("XAI_MODEL", "grok-4.7")
TEMPERATURE = float(os.getenv("XAI_TEMPERATURE", "0.2"))  # low: this is extraction, not creative writing
TIMEOUT = (10, int(os.getenv("XAI_TIMEOUT", "120")))
MAX_ATTEMPTS = 3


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
                elif isinstance(part, dict) and part.get("type") in ("output_text", "text"):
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


def _parse_json(text):
    text = text.strip()
    fenced = re.match(r"^```(?:json)?\s*(.*?)\s*```$", text, re.S)
    if fenced:
        text = fenced.group(1)
    try:
        return json.loads(text)
    except ValueError:
        start, end = text.find("{"), text.rfind("}")
        if start != -1 and end > start:
            return json.loads(text[start:end + 1])
        raise


def has_api_key():
    key = os.getenv("XAI_API_KEY", "").strip()
    return bool(key) and "your-key-here" not in key and not key.startswith("<")


def current_model():
    return MODEL


def call_json(messages, schema, name):
    """Return (data, error). error is None on success, else one of:
    no_key, auth, rate_limited, network, bad_response."""
    if not has_api_key():
        return None, "no_key"

    api_key = os.getenv("XAI_API_KEY", "").strip()
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    variants = [
        ("responses", {"model": MODEL, "input": messages, "temperature": TEMPERATURE,
                       "text": {"format": {"type": "json_schema", "name": name, "schema": schema, "strict": True}}}),
        ("chat", {"model": MODEL, "messages": messages, "temperature": TEMPERATURE,
                  "response_format": {"type": "json_schema", "json_schema": {"name": name, "schema": schema, "strict": True}}}),
        ("chat", {"model": MODEL, "messages": messages, "temperature": TEMPERATURE, "response_format": {"type": "json_object"}}),
    ]
    last_error = "bad_response"

    for kind, payload in variants:
        url = f"{BASE_URL}/responses" if kind == "responses" else f"{BASE_URL}/chat/completions"
        for attempt in range(MAX_ATTEMPTS):
            try:
                response = requests.post(url, headers=headers, json=payload, timeout=TIMEOUT)
            except requests.RequestException as error:
                print(f"[grok] {kind} request failed (attempt {attempt + 1}): {error}", file=sys.stderr)
                last_error = "network"
                time.sleep(min(2 ** attempt, 4))
                continue

            status = response.status_code
            if status in (401, 403) or (status == 400 and "api key" in response.text.lower()):
                print(f"[grok] authentication problem, status {status}", file=sys.stderr)
                return None, "auth"
            if status == 429:
                print("[grok] rate limited", file=sys.stderr)
                return None, "rate_limited"
            if status >= 500:
                last_error = "network"
                time.sleep(min(2 ** attempt, 4))
                continue
            if status >= 400:
                print(f"[grok] {kind} rejected request, status {status}", file=sys.stderr)
                last_error = "bad_response"
                break  # try the next, simpler variant

            try:
                text = _extract_text(response.json())
                if not text:
                    last_error = "bad_response"
                    break
                return _parse_json(text), None
            except ValueError as error:
                print(f"[grok] invalid JSON: {error}", file=sys.stderr)
                last_error = "bad_response"
                break
    return None, last_error
