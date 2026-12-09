import os

from pydantic import ValidationError

from grok import call_json, has_api_key
from prompts import build_analyze_messages, build_srs_messages
from questions import CATEGORIES, all_questions
from rules import deterministic_analyze, deterministic_srs, detect_category, extract_signals
from schemas import AnalysisResult, SRSResult, schema_for


def analyze(request_text, category=None):
    detected, confidence = detect_category(request_text)
    chosen = category if category in ("website", "app", "service") else detected
    confidence = "explicit" if category in ("website", "app", "service") else confidence
    signals = extract_signals(request_text)
    fallback = deterministic_analyze(request_text, chosen)

    if has_api_key():
        raw = call_json(
            build_analyze_messages(request_text, chosen, signals),
            schema_for(AnalysisResult),
            "analysis_result",
        )
        if raw:
            try:
                result = AnalysisResult.model_validate(raw)
                dumped = result.model_dump()
                valid_ids = {question["id"] for question in all_questions(chosen)}
                filtered = {key: value for key, value in dumped["suggestedAnswers"].items() if key in valid_ids}
                dumped["suggestedAnswers"] = {**fallback.get("suggestedAnswers", {}), **filtered}
                return {
                    **dumped,
                    "category": chosen,
                    "categoryConfidence": confidence,
                    "signals": signals,
                    "source": "ai",
                }
            except ValidationError as error:
                print(f"[engine] analysis validation failed: {error}", flush=True)

    return {
        **fallback,
        "category": chosen,
        "categoryConfidence": confidence,
        "signals": signals,
        "source": "rules",
    }


def build_srs(request_text, category, analysis, answers, request_answers=None):
    chosen = category if category in CATEGORIES else "website"
    request_answers = request_answers or {}
    fallback = deterministic_srs(request_text, chosen, analysis, answers, request_answers)

    if has_api_key():
        raw = call_json(
            build_srs_messages(request_text, chosen, analysis, answers, request_answers),
            schema_for(SRSResult),
            "srs_result",
        )
        if raw:
            try:
                result = SRSResult.model_validate(raw)
                return {**result.model_dump(), "source": "ai"}
            except ValidationError as error:
                print(f"[engine] SRS validation failed: {error}", flush=True)

    return {**fallback, "source": "rules"}
