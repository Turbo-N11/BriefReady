import re

from pydantic import ValidationError

from estimation import build_estimate
from grok import call_json, has_api_key
from language import detect_language
from prompts import build_analyze_messages, build_srs_messages
from questions import CATEGORIES, all_questions
from risk import build_risk_management
from rules import (
    FEATURE_BY_KEY, SRS_HEADINGS, build_understanding, conflicting_budgets, conflicting_page_counts,
    deterministic_analyze, deterministic_srs, detect_category, extract_signals, open_questions,
)
from schemas import AnalysisResult, SRSResult, schema_for

NUMBER = re.compile(r"\d+(?:[.,]\d+)*")
REFERENCE = re.compile(r"\b(?:[A-Z]{1,4}-\d{1,4}|[Ss]ection\s+\d+)\b")


def _norm(text):
    return re.sub(r"\s+", " ", text or "").strip().lower()


def _numbers(text):
    return {token.replace(",", "") for token in NUMBER.findall(REFERENCE.sub(" ", text or ""))}


def _words(text):
    return set(re.findall(r"[a-z]{3,}", _norm(text)))


def _concept_covered(fallback, model):
    """Check the model actually stated the fallback fact, not just shared its quote."""
    key = fallback.get("key") or ""
    text = _norm(fallback.get("text"))
    model_text = _norm(model.get("text"))
    combined = f"{model_text} {_norm(model.get('quote'))}"
    if key in FEATURE_BY_KEY:
        return any(re.search(r"(?<![\w-])" + re.escape(word) + r"(?![\w-])", combined) for word in FEATURE_BY_KEY[key][1])
    if key.startswith("platform:"):
        return bool(re.search(r"\b" + re.escape(key.split(":", 1)[1]) + r"\b", model_text))
    if key == "budget":
        return "budget" in model_text or any(number in model_text for number in re.findall(r"\d[\d,]*", text))
    if key.startswith("date:"):
        value = _norm(text.replace("timing mentioned:", "").strip(" ."))
        return bool(value and (value in model_text or any(word in model_text for word in ("date", "timing", "launch", "deadline"))))
    if key.startswith("pages:"):
        return any(number in model_text for number in re.findall(r"\d+", text))
    if key.startswith("quantity:"):
        return _norm(text.replace("scope quantity mentioned:", "").strip(" .")) in model_text
    if key.startswith("contact:"):
        return any(word in model_text for word in ("phone", "call", "email", "whatsapp", "contact"))
    if key.startswith("surface:"):
        return _norm(text.replace("project surface mentioned:", "").strip(" .")) in model_text
    if key == "exclusion":
        return any(word in model_text for word in ("exclud", "out of scope", "not included", "no "))
    if key == "content":
        return any(word in model_text for word in ("provide", "content", "text", "images", "logo", "pics", "photos"))
    if key.startswith("platform-uncertain:"):
        return "platform" in model_text or key.split(":", 1)[1] in model_text
    if key.startswith("vague:"):
        return True
    return False


def _same_point(left, right):
    """True when two points describe the same fact, even with different wording."""
    left_text, right_text = _norm(left.get("text")), _norm(right.get("text"))
    if left_text and right_text and (left_text in right_text or right_text in left_text):
        return True
    left_words, right_words = _words(left_text), _words(right_text)
    if left_words and right_words and len(left_words & right_words) / len(left_words | right_words) >= 0.45:
        return True
    left_quote, right_quote = _norm(left.get("quote")), _norm(right.get("quote"))
    quote_overlap = bool(left_quote and right_quote and (left_quote in right_quote or right_quote in left_quote))
    return quote_overlap and _concept_covered(left, right)


# --------------------------------------------------------------------------- analysis
def verify_analysis(result, request_text, category, fallback):
    """Reject anything the model claims that the request does not support.

    Returns (cleaned_result | None, dropped_count)."""
    haystack = _norm(request_text)
    valid = {question["id"]: question for question in all_questions(category)}
    kept, dropped, claimed = [], 0, 0
    for point in result["points"]:
        if point["label"] in ("confirmed", "unclear"):
            claimed += 1
            quote = point.get("quote")
            if not quote or _norm(quote) not in haystack:
                dropped += 1
                continue
        else:
            point["quote"] = None
        kept.append(point)
    if (claimed and dropped / claimed > 0.5) or not kept:
        return None, dropped

    # Never let a model omission hide a fact the deterministic pass found.
    for point in fallback.get("points", []):
        if point.get("label") not in ("confirmed", "unclear"):
            continue
        if any(_same_point(point, existing) for existing in kept):
            continue
        kept.append({**point})
    if len(kept) > 20:
        kept = kept[:20]

    blocked_fields = set()
    budget_values = conflicting_budgets(request_text)
    if budget_values:
        blocked_fields.add("budget")
        kept = [
            point for point in kept
            if not (
                point.get("label") == "confirmed"
                and point.get("kind") == "constraint"
                and (
                    re.search(r"\bbudget\b", point.get("text", "") + " " + (point.get("quote") or ""), re.I)
                    or any(value in _norm(point.get("text", "") + " " + (point.get("quote") or "")) for value in budget_values)
                )
            )
        ]
    page_values = conflicting_page_counts(request_text)
    if page_values:
        blocked_fields.add("pageCount")
        kept = [
            point for point in kept
            if not (
                point.get("label") == "confirmed"
                and point.get("kind") == "deliverable"
                and any(value in _norm(point.get("text", "") + " " + (point.get("quote") or "")) for value in page_values)
            )
        ]

    for index, point in enumerate(kept, 1):
        point["id"] = f"p{index}"

    from_rules = fallback.get("suggestedAnswers", {})
    from_model = {}
    for key, value in (result.get("suggestedAnswers") or {}).items():
        question = valid.get(key)
        if not question or not str(value).strip():
            continue
        if question["field"] in blocked_fields:
            continue
        # accept only values written in the request, or an option the offline rules also found
        if _norm(value) in haystack or (value in question["options"] and key in from_rules):
            from_model[key] = value
    suggested = {**from_rules, **from_model}

    questions, seen = [], set()
    for question in result.get("questions", []):
        if question["id"] in suggested or question["id"] in seen:
            continue
        seen.add(question["id"])
        questions.append(question)

    return {**result, "points": kept, "questions": questions[:7], "suggestedAnswers": suggested}, dropped

def analyze(request_text, category=None):
    detected, confidence = detect_category(request_text)
    explicit = category in ("website", "app", "service")
    chosen = category if explicit else detected
    base = {"category": chosen, "categoryConfidence": "explicit" if explicit else confidence, "signals": extract_signals(request_text), "language": detect_language(request_text)}
    fallback = deterministic_analyze(request_text, chosen, base["categoryConfidence"])
    status = "offline"

    if has_api_key():
        raw, error = call_json(build_analyze_messages(request_text, chosen, base["signals"]), schema_for(AnalysisResult), "analysis_result")
        if raw:
            try:
                cleaned, dropped = verify_analysis(AnalysisResult.model_validate(raw).model_dump(), request_text, chosen, fallback)
                if cleaned:
                    final = {**cleaned, **base, "source": "ai", "aiStatus": "ok", "droppedPoints": dropped}
                    final["understanding"] = build_understanding(chosen, base["categoryConfidence"], final.get("points", []), final.get("suggestedAnswers", {}), final.get("questions", []))
                    return final
                status = "unverified"
            except ValidationError as failure:
                print(f"[engine] analysis validation failed: {failure}", flush=True)
                status = "bad_response"
        else:
            status = error or "bad_response"

    final = {**fallback, **base, "source": "rules", "aiStatus": status}
    final["understanding"] = build_understanding(chosen, base["categoryConfidence"], final.get("points", []), final.get("suggestedAnswers", {}), final.get("questions", []))
    return final


# --------------------------------------------------------------------------- SRS
def verify_srs(result, request_text, category, analysis, answers, request_answers, fallback):
    sections = result["sections"]
    if len(sections) != 15:
        return None
    for index, section in enumerate(sections, 1):
        section["id"] = str(index)
        section["heading"] = SRS_HEADINGS[index - 1]

    corpus = " ".join([
        request_text,
        " ".join(str(v) for v in answers.values()),
        " ".join(str(v) for v in request_answers.values()),
        " ".join(f"{p.get('text', '')} {p.get('quote') or ''}" for p in analysis.get("points", [])),
    ])
    allowed = _numbers(corpus)

    seen_ids, downgraded = set(), 0
    for section in sections:
        for item in section["items"]:
            base, n = item["id"], 2
            while item["id"] in seen_ids:
                item["id"] = f"{base}-{n}"
                n += 1
            seen_ids.add(item["id"])
            if item["source"] != "To be confirmed" and _numbers(item["text"]) - allowed:
                item["source"] = "To be confirmed"  # a figure nobody supplied is never a fact
                item["criteria"] = ["Answer required before this can be estimated."]
                downgraded += 1
            if item["source"] == "To be confirmed" and not item["text"].lower().startswith("to be confirmed"):
                item["text"] = f"To be confirmed: {item['text']}"

    checklist = [
        {**item, "id": f"d{index + 1:03d}", "done": False}
        for index, item in enumerate(i for i in result["checklist"] if i["source"] != "To be confirmed")
    ][:15]
    questions = [q["text"] for q in open_questions(category, analysis, answers, request_answers)[:7]]

    return {
        **result,
        "checklist": checklist,
        "clientQuestions": questions,
        "assumptions": [],
        "timeline": fallback.get("timeline"),
        "meta": fallback["meta"],
        "readiness": fallback["readiness"],
        "downgradedItems": downgraded,
    }


def build_srs(request_text, category, analysis, answers, request_answers=None):
    chosen = category if category in CATEGORIES else "website"
    request_answers = request_answers or {}
    fallback = deterministic_srs(request_text, chosen, analysis, answers, request_answers)
    estimate = build_estimate(request_text, chosen, analysis, answers, request_answers)
    risk_management = build_risk_management(request_text, chosen, analysis, answers, request_answers, estimate)
    status = "offline"

    if has_api_key():
        raw, error = call_json(build_srs_messages(request_text, chosen, analysis, answers, request_answers), schema_for(SRSResult), "srs_result")
        if raw:
            try:
                checked = verify_srs(SRSResult.model_validate(raw).model_dump(), request_text, chosen, analysis, answers, request_answers, fallback)
                if checked:
                    return {**checked, "source": "ai", "aiStatus": "ok", "estimate": estimate, "riskManagement": risk_management}
                status = "unverified"
            except ValidationError as failure:
                print(f"[engine] SRS validation failed: {failure}", flush=True)
                status = "bad_response"
        else:
            status = error or "bad_response"

    return {**fallback, "source": "rules", "aiStatus": status, "estimate": estimate, "riskManagement": risk_management}
