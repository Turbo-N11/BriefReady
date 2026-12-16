import estimation
import risk
import rules


def make(text, category, answers=None, assumptions=None):
    analysis = rules.deterministic_analyze(text, category)
    merged = {**analysis["suggestedAnswers"], **(answers or {})}
    estimate = estimation.build_estimate(text, category, analysis, merged, analysis["suggestedAnswers"], assumptions)
    management = risk.build_risk_management(text, category, analysis, merged, analysis["suggestedAnswers"], estimate)
    return estimate, management


def titles(management):
    return [item["title"] for item in management["register"]]


def test_register_structure_and_scores():
    _, management = make("Build a website with a contact form. Budget 500000. Launch in 6 months.", "website")
    register = management["register"]
    assert register and management["total"] == len(register)
    assert management["overallScore"] == max(item["score"] for item in register)
    assert management["overallLevel"] == risk.risk_level(management["overallScore"])
    assert sum(management["counts"].values()) == len(register)
    assert [item["id"] for item in register] == [f"R-{index:03d}" for index in range(1, len(register) + 1)]
    assert [item["score"] for item in register] == sorted((item["score"] for item in register), reverse=True)
    for item in register:
        assert item["score"] == item["probability"] * item["impact"]
        assert item["level"] == risk.risk_level(item["score"])
        assert 1 <= item["probability"] <= 5 and 1 <= item["impact"] <= 5
        assert item["mitigation"] and item["contingency"] and item["trigger"] and item["owner"]
        assert item["monitoring"]["metric"] and item["monitoring"]["cadence"] and item["monitoring"]["threshold"]
    assert set(management["strategy"]) == {"mitigation", "monitoring", "management"}
    assert "summary" in management and "reviewCadence" in management
    assert "(s)" not in management["summary"] and all("(s)" not in item["description"] for item in register)


def test_vague_open_request_produces_requirement_and_schedule_risks():
    _, management = make("Build a modern website quickly, etc.", "website")
    found = set(titles(management))
    assert "Unclear or unquantified requirements" in found
    assert "Budget range is not confirmed" in found
    assert "Deadline is not confirmed" in found
    assert management["overallLevel"] == "critical"


def test_payments_and_auth_add_technical_risks():
    _, management = make(
        "Build an app with login, payments and admin panel. Budget 5000000.",
        "app",
        {"a-auth": "Email + password", "a-payments": "One-time payments", "a-admin": "Full admin with roles and reports"},
    )
    found = set(titles(management))
    assert "Payment integration or transaction failure" in found
    assert "Access control or security weakness" in found


def test_budget_overrun_and_schedule_overrun_are_flagged():
    estimate, management = make("Build an app with login and payments. Budget 5000.", "app")
    assert estimate["budget"]["status"] == "above"
    assert "Estimate exceeds the stated budget" in titles(management)

    _, schedule_management = make("Build an app with login, payments, chat, dashboard and offline sync. Launch in 1 week.", "app")
    assert "Estimated effort exceeds the deadline" in titles(schedule_management)


def test_risk_register_is_capped_and_ordered():
    _, management = make(
        "Build a complex mobile app with payments, auth, offline sync, analytics, admin panel, chat and integrations. Budget 1000. Launch in 1 week.",
        "app",
        {"a-integrations": "Maps / location, CRM or email tool", "a-privacy": "GDPR required", "a-testing": "Manual QA on main flows"},
    )
    assert len(management["register"]) <= 15
    assert management["identified"] >= management["total"]
    assert management["register"][0]["title"] == "Estimate exceeds the stated budget"
