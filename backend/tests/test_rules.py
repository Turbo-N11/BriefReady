import rules


def values(text):
    return [b["value"] for b in rules.find_budgets(text)]


def test_quantities_are_not_budgets():
    assert values("I need up to 10 pages, launch soon.") == []
    assert values("Prices under 20 pages.") == []
    assert values("Budget is 2-3 months of work") == []


def test_budget_formats():
    assert values("Budget 5000") == ["5000"]
    assert values("around ₹5k") == ["₹5k"]
    assert values("Rs. 50,000 total") == ["Rs. 50,000"]
    assert values("we can spend 5 lakh") == ["5 lakh"]
    assert values("budget ₹1,00,000-₹5,00,000") == ["₹1,00,000-₹5,00,000"]


def test_dates_need_real_months():
    assert rules.find_dates("Launch by 15 June.") == ["15 June"]
    assert rules.find_dates("June 15, 2027") == ["June 15, 2027"]
    assert rules.find_dates("a market 10 products page") == []
    assert rules.find_dates("ready in 3 weeks") == ["in 3 weeks"]


def test_asap_is_vague_not_a_date():
    analysis = rules.deterministic_analyze("Build it ASAP.", "website")
    labels = {(p["label"], p["kind"]) for p in analysis["points"] if p["label"] != "missing"}
    assert ("unclear", "scope") in labels
    assert not any(p["kind"] == "date" for p in analysis["points"])


def test_keywords_match_whole_words_only():
    analysis = rules.deterministic_analyze("Our information platform needs better performance.", "website")
    assert not [p for p in analysis["points"] if p["label"] == "confirmed" and p.get("key") in ("form", "contact_form")]


def test_negation_is_respected():
    analysis = rules.deterministic_analyze("No payments needed, a contact form please.", "website")
    keys = {p.get("key") for p in analysis["points"]}
    assert "contact_form" in keys and "payments" not in keys
    assert "exclusion" in keys
    assert rules.suggested_answers("No payments needed, a contact form please.", "website")["w-features"] == "Contact form"


def test_content_owner_is_not_overclaimed():
    answers = rules.suggested_answers("I will send the text later.", "website")
    assert answers["w-content"] == "Client provides text"


def test_vague_terms_allow_hyphens_and_plurals_of_phrases():
    quotes = [v["quote"] for v in rules.find_vague("It must be user-friendly and a few pages")]
    assert "user-friendly" in quotes and "a few" in quotes


def srs_for(text, category, answers, request_answers=None):
    analysis = rules.deterministic_analyze(text, category)
    request_answers = analysis["suggestedAnswers"] if request_answers is None else request_answers
    return rules.deterministic_srs(text, category, analysis, {**analysis["suggestedAnswers"], **answers}, request_answers)


def all_items(srs):
    return [item for section in srs["sections"] for item in section["items"]]


def test_srs_has_15_sections_and_unique_ids():
    srs = srs_for("We need an iOS app with login. Budget 5000.", "app", {})
    assert [s["id"] for s in srs["sections"]] == [str(i) for i in range(1, 16)]
    ids = [i["id"] for i in all_items(srs)]
    assert len(ids) == len(set(ids))


def test_srs_no_duplicate_requirement_across_sections():
    srs = srs_for("Build a website. Budget 3000. Launch by 15 June.", "website", {})
    texts = [i["text"] for s in srs["sections"] if s["id"] != "15" for i in s["items"] if i["source"] != "To be confirmed"]
    assert len(texts) == len(set(texts))


def test_undecided_answers_never_become_facts():
    srs = srs_for("Build a website.", "website", {"w-seo": "Not sure yet", "w-cms": "Not decided yet"})
    facts = " ".join(i["text"] for i in all_items(srs) if i["source"] != "To be confirmed")
    assert "SEO scope" not in facts and "Content editing" not in facts


def test_changed_answer_is_attributed_to_the_client():
    srs = srs_for("Budget 5000", "website", {"w-budget": "₹1,00,000-₹5,00,000"})
    sources = {i["text"]: i["source"] for i in all_items(srs)}
    assert sources["The stated budget is: ₹1,00,000-₹5,00,000."] == "Client answer"


def test_conflict_between_request_and_answer_is_flagged():
    srs = srs_for("Budget 3000", "website", {"w-budget": "Over ₹20,00,000"})
    assert any(i["text"].startswith("Conflict:") for i in all_items(srs))


def test_negative_answers_populate_out_of_scope():
    srs = srs_for("Build a website.", "website", {"w-cms": "No - static site is fine"})
    section14 = srs["sections"][13]["items"]
    assert section14 and section14[0]["source"] == "Client answer"


def test_answered_questions_leave_the_open_list():
    first = srs_for("Build a website.", "website", {})["clientQuestions"]
    answered_id = next(q["id"] for q in rules.all_questions("website") if q["text"] == first[0])
    second = srs_for("Build a website.", "website", {answered_id: "Something custom"})["clientQuestions"]
    assert first[0] not in second


def test_readiness_moves_with_answers():
    base = srs_for("Build a website.", "website", {})["readiness"]["score"]
    more = srs_for("Build a website.", "website", {"w-goal": "Lead generation", "w-pages": "2-5 pages"})["readiness"]["score"]
    assert more > base


def test_summary_uses_short_field_names():
    summary = rules.deterministic_analyze("Build a website with a contact form. Budget 3000.", "website")["summary"]
    assert "?" not in summary and "the required features" in summary


def test_section_summaries_use_natural_pluralization():
    srs = srs_for("We need an iOS app with login. Budget 5000. Launch by 15 June.", "app", {})
    paragraphs = [p for section in srs["sections"] for p in section["paragraphs"]]
    assert not any("item(s)" in p for p in paragraphs)
    assert any(p == "1 sourced item." for p in paragraphs)


def test_hinglish_budget_and_date_are_understood():
    text = "meko 5 lakh budget hai, 15 june tak launch."
    assert values(text) == ["5 lakh"]
    assert rules.find_budgets(text)[0]["quote"] == text
    assert rules.find_dates(text) == ["15 june"]


def test_hinglish_request_is_analyzed():
    text = "meko ek app banani hai jisme payment aur booking ho. 5 lakh budget hai, 15 june tak launch."
    analysis = rules.deterministic_analyze(text, "app")
    keys = {p.get("key") for p in analysis["points"] if p["label"] == "confirmed"}
    assert {"payments", "booking"} <= keys
    assert analysis["suggestedAnswers"]["a-budget"] == "5 lakh"
    assert analysis["suggestedAnswers"]["a-deadline"] == "15 june"


def test_hinglish_exclusion_beats_a_passing_mention():
    text = "Login ho pehle. Login nahi chahiye actually, bas form chahiye."
    answers = rules.suggested_answers(text, "website")
    assert "Login" not in answers.get("w-features", "")
    keys = {p.get("key") for p in rules.deterministic_analyze(text, "website")["points"] if p["label"] == "confirmed"}
    assert "exclusion" in keys and "auth" not in keys


def test_devanagari_request_keeps_verbatim_quotes():
    text = "मुझे एक वेबसाइट चाहिए जिसमें कॉन्टैक्ट फॉर्म हो और बजट 5000 रुपये है।"
    assert values(text) == ["5000"]
    assert rules.find_budgets(text)[0]["quote"] == text
    analysis = rules.deterministic_analyze(text, "website")
    assert any(p.get("key") == "contact_form" for p in analysis["points"])


def test_timeline_is_indicative_without_a_deadline():
    timeline = srs_for("Build a website.", "website", {})["timeline"]
    assert timeline["basis"] == "indicative"
    assert timeline["total"] == 6.0
    assert all(phase["weeks"] > 0 for phase in timeline["phases"])
    assert round(timeline["phases"][-1]["start"] + timeline["phases"][-1]["weeks"], 1) == timeline["total"]


def test_timeline_uses_a_deadline_answer():
    timeline = srs_for("Build a website.", "website", {"w-deadline": "2-4 weeks"})["timeline"]
    assert timeline["basis"] == "deadline"
    assert timeline["total"] == 4.0
    assert timeline["deadlineLabel"] == "2-4 weeks"


def test_timeline_reads_a_date_from_the_request():
    timeline = srs_for("We need an app. Launch by 15 June.", "app", {})["timeline"]
    assert timeline["basis"] == "deadline"
    assert 1 <= timeline["total"] <= 52
    assert timeline["deadlineLabel"]
