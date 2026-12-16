import engine
import rules

REQUEST = "We need an iOS app with login. Budget 5000. Launch by 15 June."


def fake_analysis(**overrides):
    base = {
        "category": "app", "summary": "x",
        "points": [
            {"id": "p1", "label": "confirmed", "kind": "feature", "text": "Login", "quote": "iOS app with login", "rationale": "r", "priority": "high"},
            {"id": "p2", "label": "confirmed", "kind": "constraint", "text": "Invented", "quote": "Budget 9999", "rationale": "r", "priority": "high"},
            {"id": "p3", "label": "missing", "kind": "decision", "text": "Journeys?", "quote": "should be removed", "rationale": "r", "priority": "high"},
        ],
        "questions": [{"id": "a-budget", "text": "Budget?", "reason": "r", "priority": "high"}, {"id": "a-users", "text": "Roles?", "reason": "r", "priority": "high"}],
        "suggestedAnswers": {"a-budget": "5000", "a-deadline": "1 January", "a-platform": "Mobile first", "bogus": "x"},
    }
    return {**base, **overrides}


def test_invented_quotes_are_dropped_and_missing_quotes_nulled(monkeypatch):
    fallback = rules.deterministic_analyze(REQUEST, "app")
    cleaned, dropped = engine.verify_analysis(fake_analysis(), REQUEST, "app", fallback)
    assert dropped == 1
    points = cleaned["points"]
    assert [p["id"] for p in points] == [f"p{i}" for i in range(1, len(points) + 1)]
    assert points[0]["text"] == "Login" and points[0]["quote"] == "iOS app with login"
    # the invented budget is gone and the deterministic facts were merged back in
    assert all(p["text"] != "Invented" for p in points)
    assert all("9999" not in (p.get("quote") or "") for p in points)
    assert all(p["quote"] is None for p in points if p["label"] == "missing")
    assert any("5000" in p["text"] for p in points)


def test_unsupported_suggested_answers_are_rejected():
    fallback = rules.deterministic_analyze(REQUEST, "app")
    cleaned, _ = engine.verify_analysis(fake_analysis(), REQUEST, "app", fallback)
    assert cleaned["suggestedAnswers"]["a-budget"] == "5000"
    assert cleaned["suggestedAnswers"]["a-deadline"] == "15 June"  # from rules, not the model's invention
    assert "a-platform" not in cleaned["suggestedAnswers"] or cleaned["suggestedAnswers"]["a-platform"] == "iOS only"
    assert "bogus" not in cleaned["suggestedAnswers"]


def test_answered_questions_are_removed_from_model_questions():
    fallback = rules.deterministic_analyze(REQUEST, "app")
    cleaned, _ = engine.verify_analysis(fake_analysis(), REQUEST, "app", fallback)
    assert [q["id"] for q in cleaned["questions"]] == ["a-users"]


def test_mostly_invented_analysis_falls_back(monkeypatch):
    bad = fake_analysis(points=[{"id": "p1", "label": "confirmed", "kind": "feature", "text": "t", "quote": "not in request", "rationale": "r", "priority": "high"}])
    fallback = rules.deterministic_analyze(REQUEST, "app")
    assert engine.verify_analysis(bad, REQUEST, "app", fallback)[0] is None


def test_ai_srs_numbers_must_come_from_evidence():
    analysis = rules.deterministic_analyze(REQUEST, "app")
    answers, request_answers = analysis["suggestedAnswers"], analysis["suggestedAnswers"]
    fallback = rules.deterministic_srs(REQUEST, "app", analysis, answers, request_answers)
    sections = [{"id": f"{i}.", "heading": "x", "paragraphs": [], "items": []} for i in range(1, 16)]
    sections[3]["items"] = [
        {"id": "FR-001", "text": "The app shall support 10000 users.", "source": "Original request", "priority": "high", "criteria": ["c"], "evidence": None},
        {"id": "FR-001", "text": "The app shall launch by 15 June.", "source": "Original request", "priority": "high", "criteria": ["c"], "evidence": "Launch by 15 June."},
    ]
    result = {"title": "t", "subtitle": "s", "summary": "x", "sections": sections, "checklist": sections[3]["items"], "clientQuestions": ["old"]}
    checked = engine.verify_srs(result, REQUEST, "app", analysis, answers, request_answers, fallback)
    invented, supported = checked["sections"][3]["items"]
    assert invented["source"] == "To be confirmed" and invented["text"].startswith("To be confirmed:")
    assert supported["source"] == "Original request"
    assert invented["id"] != supported["id"]  # duplicate id repaired
    assert all(item["source"] != "To be confirmed" for item in checked["checklist"])
    assert [s["heading"] for s in checked["sections"]] == rules.SRS_HEADINGS


def test_wrong_section_count_falls_back():
    analysis = rules.deterministic_analyze(REQUEST, "app")
    fallback = rules.deterministic_srs(REQUEST, "app", analysis, {}, {})
    result = {"title": "t", "subtitle": "s", "summary": "x", "sections": [], "checklist": [], "clientQuestions": []}
    assert engine.verify_srs(result, REQUEST, "app", analysis, {}, {}, fallback) is None


def test_ai_failure_is_reported_not_silent(monkeypatch):
    monkeypatch.setattr(engine, "has_api_key", lambda: True)
    monkeypatch.setattr(engine, "call_json", lambda *a, **k: (None, "rate_limited"))
    result = engine.analyze(REQUEST, "app")
    assert result["source"] == "rules" and result["aiStatus"] == "rate_limited"


def test_hinglish_input_is_labelled_and_analyzed_offline():
    result = engine.analyze("meko ek app chahiye jisme login ho. Budget 5000 hai.", "app")
    assert result["language"] == "hinglish"
    assert result["source"] == "rules"
    assert any(p.get("key") == "auth" for p in result["points"])
    assert result["suggestedAnswers"]["a-budget"] == "5000"

