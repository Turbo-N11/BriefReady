import estimation
import rules


def make(text, category, answers=None, assumptions=None):
    analysis = rules.deterministic_analyze(text, category)
    merged = {**analysis["suggestedAnswers"], **(answers or {})}
    return estimation.build_estimate(text, category, analysis, merged, analysis["suggestedAnswers"], assumptions)


def test_estimates_are_internally_consistent_for_all_categories():
    cases = [
        ("Build a website with a contact form.", "website"),
        ("Build an app with login and a dashboard.", "app"),
        ("Deliver a two-day consulting workshop and written report.", "service"),
    ]
    for text, category in cases:
        result = make(text, category)
        fp = result["functionPoints"]
        assert fp["unadjusted"] > 0 and fp["components"]
        assert 0.65 <= fp["vaf"] <= 1.35
        assert fp["adjusted"] == round(fp["unadjusted"] * fp["vaf"], 2)
        assert sum(row["subtotal"] for row in fp["counts"]) == fp["unadjusted"]
        drivers = fp["drivers"]
        assert 1 <= len(drivers) <= 5
        assert [row["weight"] for row in drivers] == sorted((row["weight"] for row in drivers), reverse=True)
        assert all(0 < row["share"] <= 100 for row in drivers)
        assert abs(sum(row["share"] for row in drivers) - min(100.0, sum(row["weight"] for row in drivers) / fp["unadjusted"] * 100.0)) < 0.5
        for component in fp["components"]:
            assert component["weight"] == estimation.WEIGHTS[component["type"]][component["complexity"]]
        assert "(s)" not in " ".join(result["assumptions"])
        assert all("(s)" not in component["basis"] for component in fp["components"])

        inputs = result["inputs"]
        effort = result["effort"]
        duration = result["duration"]
        cost = result["cost"]
        assert effort["likely"] == round(fp["adjusted"] * inputs["productivity"], 1)
        assert effort["low"] <= effort["likely"] <= effort["high"]
        capacity = inputs["teamSize"] * inputs["hoursPerWeek"]
        assert duration["likely"] == round(effort["likely"] / capacity, 1)
        assert duration["low"] <= duration["likely"] <= duration["high"]
        expected_cost = estimation._round_nearest_hundred(effort["likely"] * inputs["blendedRate"] * (1 + inputs["contingency"]))
        assert cost["likely"] == expected_cost
        assert cost["low"] <= cost["likely"] <= cost["high"]


def test_more_confirmed_scope_increases_estimate():
    small = make("Build a website with a contact form.", "website")
    large = make(
        "Build an online store with login, payments, search, booking and a dashboard.",
        "website",
        {"w-features": "Contact form, Booking / calendar, Blog, E-commerce / checkout, Search, Login / accounts"},
    )
    assert large["functionPoints"]["adjusted"] > small["functionPoints"]["adjusted"]
    assert large["cost"]["likely"] > small["cost"]["likely"]
    names = {component["name"] for component in large["functionPoints"]["components"]}
    assert "Payment gateway" in names and "Sign-up / login" in names


def test_negated_or_absent_features_are_not_counted():
    result = make("Build a website with a contact form. No payments, no login.", "website", {"w-features": "Contact form"})
    names = {component["name"] for component in result["functionPoints"]["components"]}
    assert "Contact / enquiry form" in names
    assert "Payment gateway" not in names and "Sign-up / login" not in names


def test_budget_parsing_and_budget_check():
    assert estimation.parse_budget("₹50,000-₹2,00,000")["ceiling"] == 200000
    assert estimation.parse_budget("5 lakh")["ceiling"] == 500000
    assert estimation.parse_budget("under ₹5k")["ceiling"] == 5000
    assert estimation.parse_budget("Over ₹10,00,000")["kind"] == "minimum"
    assert estimation.parse_budget("Over ₹10,00,000")["ceiling"] is None
    assert estimation.parse_budget("no numbers here") is None

    over = make("Build a website with a contact form. Budget 3000.", "website")
    assert over["budget"]["status"] == "above"

    within = make("Build a website with a contact form.", "website", {"w-budget": "Over ₹50,00,000"})
    assert within["budget"]["status"] in ("within", "no_ceiling")


def test_assumption_overrides_change_cost_and_duration():
    base = make("Build a website with a contact form.", "website")
    doubled_rate = make("Build a website with a contact form.", "website", assumptions={"blendedRate": 1400})
    assert abs(doubled_rate["cost"]["likely"] - base["cost"]["likely"] * 2) <= 200
    bigger_team = make("Build a website with a contact form.", "website", assumptions={"teamSize": 2})
    assert bigger_team["duration"]["likely"] < base["duration"]["likely"]
    lower_productivity = make("Build a website with a contact form.", "website", assumptions={"productivity": 1})
    assert lower_productivity["effort"]["likely"] < base["effort"]["likely"]
    no_contingency = make("Build a website with a contact form.", "website", assumptions={"contingency": 0})
    assert no_contingency["cost"]["likely"] < base["cost"]["likely"]


def test_sme_defaults_fit_small_website_budget_and_deadline():
    result = make("Build a website with a contact form. Budget 60k. Launch in 4 weeks.", "website")
    assert result["inputs"]["blendedRate"] == 700.0
    assert result["inputs"]["productivity"] == 2.0
    assert result["budget"]["status"] == "within"
    assert result["schedule"]["status"] == "fits"
    assert result["cost"]["likely"] <= 60000
    assert result["duration"]["likely"] <= 4.0


def test_schedule_check_uses_confirmed_deadline():
    result = make("Build an app with login, payments, chat, dashboard and offline sync. Launch in 1 week.", "app")
    assert result["schedule"]["basis"] == "deadline"
    assert result["schedule"]["plannedWeeks"] == 1.0
    assert result["schedule"]["status"] == "exceeds"


def test_constraint_fit_explains_affordable_budget_and_schedule():
    result = make("Build a website with a contact form. Budget 60k. Launch in 4 weeks.", "website")
    fit = result["fit"]
    assert fit["budget"]["status"] == "fits"
    assert fit["budget"]["affordableHours"] >= result["effort"]["likely"]
    assert fit["budget"]["affordableAdjustedFp"] >= result["functionPoints"]["adjusted"]
    assert fit["schedule"]["status"] == "fits"
    assert fit["schedule"]["requiredWeeklyHours"] < fit["schedule"]["availableWeeklyHours"]
    assert "60,000" in fit["budget"]["message"]


def test_constraint_fit_quantifies_budget_overrun_and_scope_cut():
    result = make("Build a website with a contact form. Budget 3000.", "website")
    fit = result["fit"]
    assert fit["budget"]["status"] == "over"
    assert fit["budget"]["affordableHours"] < result["effort"]["likely"]
    assert fit["budget"]["requiredRate"] < result["inputs"]["blendedRate"]
    assert 0 < fit["budget"]["scopeReductionPct"] < 100
    assert fit["budget"]["gapAmount"] == result["cost"]["likely"] - 3000
    assert "cut scope" in fit["budget"]["message"]


def test_constraint_fit_quantifies_deadline_overrun_and_team_size():
    result = make("Build an app with login, payments, chat, dashboard and offline sync. Launch in 1 week.", "app")
    fit = result["fit"]
    assert fit["schedule"]["status"] == "over"
    assert fit["schedule"]["requiredTeamSize"] > fit["schedule"]["currentTeamSize"]
    assert fit["schedule"]["suggestedTeamSize"] > fit["schedule"]["currentTeamSize"]
    assert fit["schedule"]["requiredWeeklyHours"] > fit["schedule"]["availableWeeklyHours"]
    assert "more people" in fit["schedule"]["message"]
