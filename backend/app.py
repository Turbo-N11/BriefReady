import os
import time
from typing import Any, Literal

from dotenv import load_dotenv
import io

from flask import Flask, abort, jsonify, request, send_file, send_from_directory
from flask_cors import CORS
from pydantic import BaseModel, Field, ValidationError, field_validator

load_dotenv()

import engine  # noqa: E402
from docx_export import build_docx  # noqa: E402  (after load_dotenv so grok.py sees the environment)
from estimation import build_estimate  # noqa: E402
from grok import current_model, has_api_key  # noqa: E402
from questions import CATEGORIES  # noqa: E402
from risk import build_risk_management  # noqa: E402

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DIST_DIR = os.path.abspath(os.path.join(BASE_DIR, "..", "frontend", "dist"))

app = Flask(__name__, static_folder=None)
app.config["MAX_CONTENT_LENGTH"] = 512 * 1024  # 512 KB is far more than any brief needs
origins = [o.strip() for o in os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",") if o.strip()]
CORS(app, resources={r"/api/*": {"origins": origins}})

RATE_WINDOW = 60
RATE_LIMIT = int(os.getenv("RATE_LIMIT", "30"))
TRUST_PROXY = os.getenv("TRUST_PROXY") == "1"
hits: dict[str, list[float]] = {}
VALID_QUESTION_IDS = {q["id"] for cat in CATEGORIES.values() for q in cat["questions"]}


class AnalyzePayload(BaseModel):
    request: str = Field(min_length=8, max_length=12000)
    category: Literal["auto", "website", "app", "service"] = "auto"


class SRSPayload(BaseModel):
    request: str = Field(min_length=8, max_length=12000)
    category: Literal["website", "app", "service"] = "website"
    analysis: dict[str, Any]
    answers: dict[str, str] = Field(default_factory=dict)
    requestAnswers: dict[str, str] = Field(default_factory=dict)

    @field_validator("answers", "requestAnswers")
    @classmethod
    def clean_answers(cls, value):
        cleaned = {}
        for key, answer in value.items():
            if key in VALID_QUESTION_IDS and answer and answer.strip():
                cleaned[key] = answer.strip()[:500]
        return cleaned


class EstimateAssumptions(BaseModel):
    blendedRate: float | None = Field(default=None, ge=100, le=50000)
    productivity: float | None = Field(default=None, ge=1, le=80)
    teamSize: float | None = Field(default=None, ge=0.5, le=50)
    hoursPerWeek: float | None = Field(default=None, ge=5, le=100)
    contingency: float | None = Field(default=None, ge=0, le=1)


class EstimatePayload(SRSPayload):
    assumptions: EstimateAssumptions | None = None


def client_ip():
    if TRUST_PROXY:
        forwarded = request.headers.get("X-Forwarded-For", "")
        if forwarded:
            return forwarded.split(",")[0].strip()
    return request.remote_addr or "unknown"


def rate_limited():
    now = time.time()
    ip = client_ip()
    recent = [t for t in hits.get(ip, []) if now - t < RATE_WINDOW]
    recent.append(now)
    hits[ip] = recent
    if len(hits) > 1000:  # prune idle clients so the table cannot grow without bound
        for key in [k for k, v in hits.items() if not v or now - v[-1] >= RATE_WINDOW]:
            hits.pop(key, None)
    return len(recent) > RATE_LIMIT


def error_response(message, status):
    return jsonify({"error": message}), status


@app.after_request
def security_headers(response):
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "no-referrer")
    return response


@app.errorhandler(404)
def not_found(_):
    if request.path.startswith("/api/"):
        return error_response("Not found.", 404)
    return "Not found", 404


@app.errorhandler(413)
def too_large(_):
    return error_response("Request is too large.", 413)


@app.errorhandler(Exception)
def unexpected(error):
    from werkzeug.exceptions import HTTPException
    if isinstance(error, HTTPException):
        return error
    app.logger.exception("Unhandled error")
    return error_response("Something went wrong on our side. Please try again.", 500)


@app.get("/api/health")
def health():
    ai = has_api_key()
    return jsonify({"status": "ok", "mode": "ai" if ai else "offline", "model": current_model() if ai else None})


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


@app.post("/api/estimate")
def estimate_endpoint():
    if rate_limited():
        return error_response("Too many requests. Please wait a moment.", 429)
    try:
        payload = EstimatePayload.model_validate(request.get_json(silent=True) or {})
    except ValidationError as error:
        return error_response(error.errors()[0]["msg"], 400)
    request_text = payload.request.strip()
    overrides = payload.assumptions.model_dump(exclude_none=True) if payload.assumptions else {}
    estimate = build_estimate(request_text, payload.category, payload.analysis, payload.answers, payload.requestAnswers, overrides)
    risk_management = build_risk_management(request_text, payload.category, payload.analysis, payload.answers, payload.requestAnswers, estimate)
    return jsonify({"estimate": estimate, "riskManagement": risk_management})


@app.post("/api/export/docx")
def export_docx():
    if rate_limited():
        return error_response("Too many requests. Please wait a moment.", 429)
    srs = request.get_json(silent=True)
    sections = srs.get("sections") if isinstance(srs, dict) else None
    if not isinstance(sections, list) or not 1 <= len(sections) <= 30:
        return error_response("Send the generated brief to export it.", 400)
    data = build_docx(srs)
    return send_file(io.BytesIO(data), as_attachment=True, download_name="briefready-project-brief.docx",
                     mimetype="application/vnd.openxmlformats-officedocument.wordprocessingml.document")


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
    if os.path.isfile(os.path.join(DIST_DIR, "index.html")):
        return send_from_directory(DIST_DIR, "index.html")
    return "<h1>BriefReady frontend is not built yet. Run npm run build in the frontend folder.</h1>"


if __name__ == "__main__":
    app.run(host=os.getenv("HOST", "127.0.0.1"), port=int(os.getenv("PORT", "5000")), debug=os.getenv("FLASK_DEBUG") == "1")
