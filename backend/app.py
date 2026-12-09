import os
import time
from typing import Any, Literal

from dotenv import load_dotenv
from flask import Flask, abort, jsonify, request, send_from_directory
from flask_cors import CORS
from pydantic import BaseModel, Field, ValidationError

import engine
from grok import has_api_key
from questions import CATEGORIES

load_dotenv()

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DIST_DIR = os.path.abspath(os.path.join(BASE_DIR, "..", "frontend", "dist"))

app = Flask(__name__, static_folder=None)
CORS(app, resources={r"/api/*": {"origins": "*"}})

RATE_WINDOW = 60
RATE_LIMIT = 30
hits = {}


class AnalyzePayload(BaseModel):
    request: str = Field(min_length=8, max_length=12000)
    category: Literal["auto", "website", "app", "service"] = "auto"


class SRSPayload(BaseModel):
    request: str = Field(min_length=8, max_length=12000)
    category: Literal["website", "app", "service"] = "website"
    analysis: dict[str, Any]
    answers: dict[str, str] = Field(default_factory=dict)
    requestAnswers: dict[str, str] = Field(default_factory=dict)


def rate_limited():
    ip = request.remote_addr or "unknown"
    now = time.time()
    recent = [timestamp for timestamp in hits.get(ip, []) if now - timestamp < RATE_WINDOW]
    recent.append(now)
    hits[ip] = recent
    return len(recent) > RATE_LIMIT


def error_response(message, status):
    return jsonify({"error": message}), status


@app.get("/api/health")
def health():
    mode = "ai" if has_api_key() else "offline"
    return jsonify({"status": "ok", "mode": mode, "model": "grok-4.7" if mode == "ai" else None})


@app.get("/api/categories")
def categories():
    return jsonify(CATEGORIES)


@app.post("/api/analyze")
def analyze_endpoint():
    if rate_limited():
        return error_response("Too many requests. Please wait a moment.", 429)
    try:
        payload = AnalyzePayload.model_validate(request.get_json(silent=True) or {})
    except ValidationError as error:
        return error_response(error.errors()[0]["msg"], 400)
    category = None if payload.category == "auto" else payload.category
    return jsonify(engine.analyze(payload.request.strip(), category))


@app.post("/api/srs")
def srs_endpoint():
    if rate_limited():
        return error_response("Too many requests. Please wait a moment.", 429)
    try:
        payload = SRSPayload.model_validate(request.get_json(silent=True) or {})
    except ValidationError as error:
        return error_response(error.errors()[0]["msg"], 400)
    return jsonify(engine.build_srs(payload.request.strip(), payload.category, payload.analysis, payload.answers, payload.requestAnswers))


@app.route("/", defaults={"path": ""})
@app.route("/<path:path>")
def spa(path):
    if path.startswith("api/"):
        abort(404)
    target = os.path.normpath(os.path.join(DIST_DIR, path))
    if os.path.commonpath([target, DIST_DIR]) != DIST_DIR:
        abort(404)
    if path and os.path.isfile(target):
        return send_from_directory(DIST_DIR, path)
    index = os.path.join(DIST_DIR, "index.html")
    if os.path.isfile(index):
        return send_from_directory(DIST_DIR, "index.html")
    return "<h1>BriefReady frontend is not built yet. Run npm run build.</h1>"


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "5000")), debug=os.getenv("FLASK_DEBUG") == "1")
