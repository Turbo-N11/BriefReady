"""Function Point Analysis (IFPUG-style) cost estimation for BriefReady.

The estimate is deterministic and traceable: every function-point component is
triggered by a confirmed point in the request or by an explicit client answer.
Nothing is invented from vague wording, and every figure is labelled indicative.
"""
import math
import re

import rules

PRODUCTIVITY_HOURS_PER_FP = {"website": 2.0, "app": 2.5, "service": 1.5}
DEFAULT_RATE = 700.0
DEFAULT_TEAM_SIZE = 1.0
DEFAULT_HOURS_PER_WEEK = 30.0
DEFAULT_CONTINGENCY = 0.20
EFFORT_LOW_FACTOR = 0.80
EFFORT_HIGH_FACTOR = 1.30

WEIGHTS = {
    "ILF": {"low": 7, "average": 10, "high": 15},
    "EIF": {"low": 5, "average": 7, "high": 10},
    "EI": {"low": 3, "average": 4, "high": 6},
    "EO": {"low": 4, "average": 5, "high": 7},
    "EQ": {"low": 3, "average": 4, "high": 6},
}
TYPE_LABELS = {
    "ILF": "Internal logical file",
    "EIF": "External interface file",
    "EI": "External input",
    "EO": "External output",
    "EQ": "External inquiry",
}
GSC_FACTORS = [
    "Data communications",
    "Distributed data processing",
    "Performance",
    "Heavily used configuration",
    "Transaction rate",
    "Online data entry",
    "End-user efficiency",
    "Online update",
    "Complex processing",
    "Reusability",
    "Installation ease",
    "Operational ease",
    "Multiple sites",
    "Facilitate change",
]
NEGATIVE_START = re.compile(r"^(?:no\b|none\b|neither\b|nothing\b|not\b|without\b)", re.I)
CONFLICT_POINT = re.compile(r"conflict|two different", re.I)


def _plural(count, singular, plural=None):
    return f"{count} {singular if count == 1 else (plural or singular + 's')}"


def _number(value, fallback, low, high, allow_zero=False):
    try:
        number = float(value)
    except (TypeError, ValueError):
        return fallback
    if number != number or number < 0 or (number == 0 and not allow_zero):
        return fallback
    return min(max(number, low), high)


def normalize_assumptions(category, assumptions=None):
    assumptions = assumptions if isinstance(assumptions, dict) else {}
    return {
        "blendedRate": _number(assumptions.get("blendedRate"), DEFAULT_RATE, 100.0, 50000.0),
        "productivity": _number(assumptions.get("productivity"), PRODUCTIVITY_HOURS_PER_FP.get(category, PRODUCTIVITY_HOURS_PER_FP["website"]), 1.0, 80.0),
        "teamSize": _number(assumptions.get("teamSize"), DEFAULT_TEAM_SIZE, 0.5, 50.0),
        "hoursPerWeek": _number(assumptions.get("hoursPerWeek"), DEFAULT_HOURS_PER_WEEK, 5.0, 100.0),
        "contingency": _number(assumptions.get("contingency"), DEFAULT_CONTINGENCY, 0.0, 1.0, allow_zero=True),
    }


def _yes(value):
    if rules.is_undecided(value) or not isinstance(value, str):
        return False
    text = value.strip().lower()
    if NEGATIVE_START.match(text):
        return False
    return "not sure" not in text and "not decided" not in text and "to be confirmed" not in text


def collect_fields(category, answers, request_answers=None):
    answers = answers if isinstance(answers, dict) else {}
    request_answers = request_answers if isinstance(request_answers, dict) else {}
    fields = {}
    for question in rules.all_questions(category):
        key = question["id"]
        value = answers.get(key)
        if rules.is_undecided(value) or not isinstance(value, str):
            value = request_answers.get(key)
        fields[question["field"]] = value.strip() if isinstance(value, str) and not rules.is_undecided(value) else ""
    return fields


def _point_keys(analysis):
    points = analysis.get("points") if isinstance(analysis, dict) else []
    return {str(point.get("key") or "") for point in points or [] if point.get("label") == "confirmed"}


def _has_point(keys, name):
    return name in keys or any(key.startswith(name + ":") for key in keys)


def _point_count(keys, prefix):
    return sum(1 for key in keys if key.startswith(prefix + ":"))


def _parse_pages(value, keys, category):
    numbers = [int(number) for number in re.findall(r"\d+", value if isinstance(value, str) else "")]
    pages = max(numbers) if numbers else 0
    for key in keys:
        if key.startswith("pages:") and "conflict" not in key:
            found = [int(number) for number in re.findall(r"\d+", key)]
            if found:
                pages = max(pages, max(found))
    if category == "website" and not pages:
        pages = 1
    return pages


def _parse_roles(fields, keys, category):
    roles = 0
    user_roles = fields.get("userRoles", "").lower()
    permissions = fields.get("permissions", "").lower()
    admin_panel = fields.get("adminPanel", "").lower()
    if "three" in user_roles or "staff" in user_roles or "several roles" in permissions or "full admin" in admin_panel:
        roles = 3
    elif "customer + admin" in user_roles or "two" in user_roles or "user and admin" in permissions or _yes(admin_panel):
        roles = 2
    elif "single" in user_roles:
        roles = 1
    if _has_point(keys, "auth") and roles == 0:
        roles = 1
    if _yes(fields.get("cms")) and roles == 0:
        roles = 2
    return roles


def _integration_items(fields, keys):
    items = []
    raw = fields.get("integrations", "")
    if _yes(raw):
        for item in re.split(r",|\+|\band\b", raw.lower()):
            item = item.strip()
            if item and "payment" not in item and not NEGATIVE_START.match(item) and "not decided" not in item and "not sure" not in item:
                items.append(item)
    if _has_point(keys, "integration") and not items:
        items.append("external api")
    return items


def parse_budget(value):
    if not value or not isinstance(value, str):
        return None
    text = value.lower().replace(",", "")
    text = re.sub(r"\b(?:rs\.?|inr|rupees?)\b", " ", text)
    unbounded = bool(re.search(r"\b(?:over|above|more than|greater than|exceeding)\b", text))
    under = bool(re.search(r"\b(?:under|below|less than|up to|upto|within)\b", text))
    amounts = []
    for match in re.finditer(r"(\d+(?:\.\d+)?)\s*(k|m|lakh|lakhs|lac|lacs|crore|crores|thousand)?\b", text):
        number = float(match.group(1))
        unit = match.group(2) or ""
        if unit == "k":
            number *= 1_000
        elif unit == "m":
            number *= 1_000_000
        elif unit.startswith(("lakh", "lac")):
            number *= 100_000
        elif unit.startswith("crore"):
            number *= 10_000_000
        elif unit == "thousand":
            number *= 1_000
        amounts.append(number)
    if not amounts:
        return None
    low, high = min(amounts), max(amounts)
    if unbounded:
        kind, ceiling = "minimum", None
    elif len(amounts) >= 2:
        kind, ceiling = "range", high
    else:
        kind, ceiling = ("under" if under else "exact"), high
    return {"min": low, "max": high, "ceiling": ceiling, "kind": kind, "raw": value.strip()}


def derive_signals(category, request_text, analysis, answers, request_answers=None):
    fields = collect_fields(category, answers, request_answers)
    keys = _point_keys(analysis)
    request_lower = (request_text or "").lower()
    get = fields.get

    features = get("features", "").lower()
    goal = get("goal", "").lower()
    data_entities = get("dataEntities", "").lower()
    analytics_tools = get("analyticsTools", "").lower()
    page_list = get("pageList", "")

    contact_form = _has_point(keys, "contact_form") or "contact form" in features
    contact_any = contact_form or _has_point(keys, "contact") or bool(_point_count(keys, "contact")) or "phone enquiries" in features
    booking = _has_point(keys, "booking") or "booking" in features or "calendar" in features
    blog = _has_point(keys, "blog") or "blog" in features
    portfolio = _has_point(keys, "portfolio") or "portfolio" in features or "gallery" in features
    search = _has_point(keys, "search") or "search" in features
    cms = (category == "website" and _yes(get("cms", ""))) or _has_point(keys, "cms") or "content management" in features
    roles = _parse_roles(fields, keys, category)
    admin = (category == "app" and _yes(get("adminPanel", ""))) or roles >= 3
    commerce = (
        _has_point(keys, "commerce")
        or "e-commerce" in features
        or "checkout" in features
        or goal == "online sales"
        or (category == "app" and ("order" in data_entities or "product" in data_entities))
    )
    auth = (
        _has_point(keys, "auth")
        or "login" in features
        or "account" in features
        or (category == "app" and _yes(get("auth", "")))
    )
    payments = (
        _has_point(keys, "payments")
        or _has_point(keys, "commerce")
        or commerce
        or (category == "app" and _yes(get("payments", "")))
    )
    language_answer = get("languages", "").lower()
    multilingual = (
        _has_point(keys, "multilingual")
        or (language_answer and _yes(language_answer) and "english only" not in language_answer)
        or "multiple languages" in features
    )
    analytics = (
        _has_point(keys, "analytics")
        or (analytics_tools and _yes(analytics_tools))
        or "analytics" in get("seo", "").lower()
    )
    dashboard = (
        _has_point(keys, "dashboard")
        or "dashboard" in analytics_tools
        or "reports" in get("adminPanel", "").lower()
        or "funnel" in analytics_tools
    )
    notifications = _has_point(keys, "notifications") or (category == "app" and _yes(get("notifications", "")))
    offline = category == "app" and _yes(get("offline", ""))
    uploads = _has_point(keys, "upload") or "file upload" in request_lower
    chat = _has_point(keys, "chat") or "chat" in request_lower or "messaging" in request_lower
    newsletter = _has_point(keys, "newsletter") or "newsletter" in request_lower
    integration_items = _integration_items(fields, keys)
    named_pages = len([part for part in re.split(r"\+|,|/|\band\b", page_list) if part.strip()]) if _yes(page_list) else 0
    pages = _parse_pages(get("pageCount", ""), keys, category)
    if category == "website" and pages <= 1 and named_pages > 1:
        pages = named_pages
    data_entity_count = len([part for part in re.split(r"\+|,|\band\b", data_entities) if part.strip()]) if _yes(data_entities) else 0
    support = category == "app" and (_yes(get("support", "")) or "faq" in page_list.lower() or "faq" in get("support", "").lower())

    privacy_text = get("privacy", "").lower()
    compliance_words = bool(re.search(r"\b(?:gdpr|hipaa|dpdp|pci|soc\s*2|privacy|confidential)\b", request_lower))
    if category == "app":
        privacy = bool(privacy_text and "no special" not in privacy_text and _yes(privacy_text)) or (not privacy_text and auth) or compliance_words
    else:
        privacy = compliance_words or (category == "service" and _yes(get("confidentiality", "")))

    return {
        "fields": fields,
        "keys": keys,
        "pages": pages,
        "roles": roles,
        "contact_form": contact_form,
        "contact_any": contact_any,
        "booking": booking,
        "blog": blog,
        "portfolio": portfolio,
        "search": search,
        "cms": cms,
        "admin": admin,
        "commerce": commerce,
        "auth": auth,
        "payments": payments,
        "multilingual": multilingual,
        "analytics": analytics,
        "external_analytics": any(tool in analytics_tools for tool in ("google analytics", "plausible", "ga4")),
        "dashboard": dashboard,
        "notifications": notifications,
        "offline": offline,
        "uploads": uploads,
        "chat": chat,
        "newsletter": newsletter,
        "integration_items": integration_items,
        "integration_count": len(integration_items),
        "maps": _has_point(keys, "maps") or any("map" in item for item in integration_items),
        "pages_named": named_pages,
        "data_entities": data_entity_count,
        "support": support,
        "privacy": privacy,
        "store_accounts": get("storeAccounts", "").lower(),
        "hosting": get("hosting", "").lower(),
        "legal_pages": get("legalPages", "").lower(),
        "testing": get("testing", "").lower(),
        "feedback": get("feedbackTurnaround", "").lower(),
        "contact_person": get("contact", "").lower(),
        "ownership": get("ownership", "").lower(),
        "revisions": get("revisions", "").lower(),
        "approvals": get("approvalRounds", "").lower(),
        "backend": get("backend", "").lower(),
        "access": get("access", "").lower(),
        "content_owner": get("contentOwner", "").lower(),
        "definition_of_done": get("definitionOfDone", "") or get("acceptance", ""),
        "onboarding": get("onboarding", "").lower(),
        "platform": get("platform", "").lower(),
        "vague_count": sum(1 for point in (analysis or {}).get("points", []) if point.get("label") == "unclear"),
        "request_text": request_text or "",
    }


def _inr_text(value):
    number = str(int(round(value)))
    if len(number) <= 3:
        return "₹" + number
    head, tail = number[:-3], number[-3:]
    parts = []
    while len(head) > 2:
        parts.insert(0, head[-2:])
        head = head[:-2]
    if head:
        parts.insert(0, head)
    return "₹" + ",".join(parts) + "," + tail


def _round_nearest_hundred(value):
    return int(round(value / 100.0) * 100)


def build_components(category, s):
    items = []

    def add(kind, name, complexity, basis):
        items.append({"type": kind, "name": name, "complexity": complexity, "weight": WEIGHTS[kind][complexity], "basis": basis})

    if category == "website":
        complexity = "high" if s["pages"] >= 6 or (s["pages"] >= 4 and s["cms"]) else "average" if s["pages"] >= 2 or s["cms"] else "low"
        add("ILF", "Pages and content records", complexity, f"{_plural(s['pages'], 'page')} in scope")
        add("EQ", "Page views", "low", "Public pages must be served and browsed")
    elif category == "app":
        if s["data_entities"]:
            complexity = "high" if s["data_entities"] >= 3 else "average"
            add("ILF", "Core domain data records", complexity, f"{_plural(s['data_entities'], 'data entity group')} named")
        else:
            add("ILF", "Application data records", "average", "Core data persisted by the app")
        add("EI", "Core task / form entry", "average", "Primary user action must accept and validate input")
        add("EQ", "Core screen views", "average", "Users must browse and inspect core records")
    elif category == "service":
        add("ILF", "Engagement notes and records", "low", "Service inputs, decisions and findings kept for delivery")
        add("EI", "Service intake / information exchange", "low", "Client inputs and working sessions")
        add("EO", "Deliverable / report", "average", "Agreed service output must be produced")

    if s["auth"]:
        add("ILF", "User accounts and profiles", "high" if s["roles"] >= 3 else "average", "User accounts / sign-in requested")
        add("EI", "Sign-up / login", "average", "Users must authenticate")
    if s["roles"] >= 2 or s["admin"]:
        add("EI", "Admin / role management", "high" if s["roles"] >= 3 else "average", "Multiple roles or admin actions required")
    if s["cms"]:
        add("EI", "Content editing / CMS", "average", "Content must be editable without code")
    if s["contact_any"] or s["chat"]:
        add("ILF", "Enquiries and messages", "average", "Enquiries, messages or contact records stored")
    if s["contact_form"]:
        add("EI", "Contact / enquiry form", "low", "Visitor submits an enquiry")
    if s["chat"]:
        add("EI", "Chat / message send", "average", "Users send and receive messages")
    if s["booking"]:
        add("ILF", "Bookings or appointments", "average", "Booking or scheduling requested")
        add("EI", "Booking / appointment request", "average", "User reserves a slot")
    if s["commerce"] and not (category == "app" and s["data_entities"] and ("order" in s["fields"].get("dataEntities", "").lower() or "product" in s["fields"].get("dataEntities", "").lower())):
        add("ILF", "Products, orders and payments", "high" if s["payments"] else "average", "Commerce or checkout requested")
    if s["payments"]:
        add("EIF", "Payment gateway", "high", "External payment provider required")
        add("EI", "Checkout / payment", "high", "Customer submits a payment")
        add("EO", "Receipts / invoices", "high", "Payment confirmation or receipt required")
    if s["booking"] or s["payments"]:
        add("EQ", "Order / booking status lookup", "average", "Users check booking or order status")
    if s["search"]:
        add("EI", "Search / filter submission", "low", "User submits a search or filter")
        add("EQ", "Search results", "average", "Matched results returned")
    if s["uploads"]:
        add("ILF", "Media and file uploads", "average", "Uploaded files must be stored")
        add("EI", "File / media upload", "average", "User uploads a file")
    if s["dashboard"] or s["analytics"]:
        add("EO", "Dashboards and reports", "high" if s["dashboard"] else "average", "Reporting or analytics requested")
        add("EQ", "Dashboard / analytics views", "average", "Users view metrics or reports")
        add("EI", "Analytics / event tracking", "low", "Usage events captured")
    if s["external_analytics"]:
        add("EIF", "Analytics platform", "low", "External analytics tool named")
    integration_names = list(s["integration_items"])
    if s["maps"] and not any("map" in item for item in integration_names):
        integration_names.append("maps service")
    if integration_names:
        add("EIF", "External API integration", "high" if len(integration_names) > 1 else "average", "Integrates: " + ", ".join(integration_names[:3]))
    if s["contact_form"] or s["booking"] or s["payments"] or s["notifications"] or s["chat"] or s["newsletter"]:
        add("EO", "Notifications and confirmations", "average", "Confirmation or notification output required")
    if s["contact_form"] or s["booking"] or s["payments"] or s["notifications"] or s["chat"]:
        add("EIF", "Email delivery service", "low", "Outbound email / notification delivery")
    if s["newsletter"]:
        add("EI", "Newsletter sign-up", "low", "Visitor joins a mailing list")
    if category == "app":
        if s["support"]:
            add("EQ", "FAQ / help content", "low", "Help or support content requested")
        onboarding = s["onboarding"]
        if onboarding and _yes(onboarding) and "no onboarding" not in onboarding:
            add("EI", "Onboarding / preference setup", "low", "New-user onboarding requested")
    if category == "website" and (s["pages"] >= 2 or s["blog"] or s["portfolio"]):
        add("EQ", "Catalog / listing browsing", "average", "Multiple pages or content listings must be browsed")
    return items


def _top_drivers(components, unadjusted, limit=5):
    grouped = {}
    for component in components:
        key = (component["type"], component["name"])
        entry = grouped.setdefault(key, {"type": component["type"], "name": component["name"], "weight": 0, "count": 0})
        entry["weight"] += component["weight"]
        entry["count"] += 1
    total = unadjusted or 1
    rows = [
        {**entry, "share": round(entry["weight"] / total * 100.0, 1)}
        for entry in grouped.values()
    ]
    rows.sort(key=lambda row: (-row["weight"], row["type"], row["name"]))
    return rows[:limit]


def _vaf_ratings(category, s):
    values = [
        ("Data communications", 3 + (1 if s["integration_count"] or s["payments"] else 0) + (1 if s["offline"] or s["chat"] else 0), "External or interactive data exchange"),
        ("Distributed data processing", 3 + (1 if s["integration_count"] > 1 or s["offline"] else 0), "Multiple systems or sync required"),
        ("Performance", 3 + (1 if s["dashboard"] or s["analytics"] or s["commerce"] or s["booking"] or s["search"] else 0), "Responsive browsing or reporting"),
        ("Heavily used configuration", 3 + (1 if category == "app" or s["roles"] >= 3 else 0), "Configuration and role complexity"),
        ("Transaction rate", 3 + (1 if s["commerce"] or s["payments"] or s["booking"] else 0), "Frequent transactions or bookings"),
        ("Online data entry", 3 + (1 if s["auth"] or s["contact_form"] or s["admin"] or s["cms"] or s["uploads"] or s["booking"] else 0), "Interactive data entry"),
        ("End-user efficiency", 3 + (1 if s["dashboard"] or (category == "app" and s["onboarding"] and _yes(s["onboarding"])) else 0), "Efficiency-sensitive user flows"),
        ("Online update", 3 + (1 if s["cms"] or s["admin"] or category == "app" else 0), "Online updates to stored data"),
        ("Complex processing", min(5, 3 + (1 if s["payments"] or s["booking"] or s["search"] or s["integration_count"] or s["dashboard"] else 0) + (1 if s["offline"] or s["multilingual"] or s["chat"] else 0)), "Validation, sync or multi-step logic"),
        ("Reusability", 3 + (1 if s["cms"] or s["admin"] or category == "service" else 0), "Reusable components or content model"),
        ("Installation ease", max(1, 3 - (1 if category == "app" or s["offline"] or s["integration_count"] else 0)), "Setup and deployment constraints"),
        ("Operational ease", max(1, 3 - (1 if category == "app" or s["offline"] else 0)), "Ongoing operation and support"),
        ("Multiple sites", 3 + (1 if s["multilingual"] or s["roles"] >= 3 else 0), "Multiple languages or user groups"),
        ("Facilitate change", 3 + (1 if s["cms"] or s["admin"] or category == "service" else 0), "Configurability and future changes"),
    ]
    return [
        {"id": f"GSC-{index}", "factor": factor, "rating": max(0, min(5, int(value))), "note": note}
        for index, (factor, value, note) in enumerate(values, 1)
    ]


def budget_check(request_text, analysis, fields, likely_cost):
    points = (analysis or {}).get("points", []) if isinstance(analysis, dict) else []
    conflict = bool(rules.conflicting_budgets(request_text)) or any(
        point.get("label") == "unclear" and CONFLICT_POINT.search(f"{point.get('key', '')} {point.get('text', '')} {point.get('quote', '')}") for point in points
    )
    if conflict:
        return {"stated": False, "conflict": True, "raw": None, "range": None, "status": "conflict", "deltaPct": None, "message": "Conflicting budgets were stated; confirm which applies."}
    raw = fields.get("budget", "")
    if not _yes(raw):
        budgets = rules.find_budgets(request_text)
        raw = budgets[0]["value"] if budgets else ""
    if not raw:
        return {"stated": False, "conflict": False, "raw": None, "range": None, "status": "not_stated", "deltaPct": None, "message": "No budget range was confirmed."}
    parsed = parse_budget(raw)
    if not parsed:
        return {"stated": True, "conflict": False, "raw": raw, "range": None, "status": "unparsed", "deltaPct": None, "message": "Budget was stated but could not be read as a number."}
    ceiling = parsed["ceiling"]
    range_info = {"min": parsed["min"], "max": parsed["max"], "ceiling": ceiling, "kind": parsed["kind"]}
    if ceiling is None:
        return {"stated": True, "conflict": False, "raw": parsed["raw"], "range": range_info, "status": "no_ceiling", "deltaPct": None, "message": "Budget is stated as a minimum; no ceiling to compare."}
    delta = round((likely_cost - ceiling) / ceiling * 100.0, 1) if ceiling else None
    if likely_cost > ceiling:
        message = f"Likely estimate ({_inr_text(likely_cost)}) exceeds the stated ceiling ({_inr_text(ceiling)})."
        return {"stated": True, "conflict": False, "raw": parsed["raw"], "range": range_info, "status": "above", "deltaPct": delta, "message": message}
    message = f"Likely estimate ({_inr_text(likely_cost)}) is within the stated budget ceiling ({_inr_text(ceiling)})."
    return {"stated": True, "conflict": False, "raw": parsed["raw"], "range": range_info, "status": "within", "deltaPct": delta, "message": message}


def schedule_check(request_text, category, answers, request_answers, likely_weeks):
    merged = {**(request_answers or {}), **(answers or {})}
    timeline = rules.build_timeline(category, request_text, merged)
    planned = float(timeline.get("total") or 0)
    basis = timeline.get("basis", "indicative")
    deadline_label = timeline.get("deadlineLabel")
    if planned <= 0:
        return {"plannedWeeks": planned, "basis": basis, "deadlineLabel": deadline_label, "status": "fits", "deltaWeeks": 0.0, "message": "No schedule baseline available."}
    delta = round(likely_weeks - planned, 1)
    if likely_weeks > planned * 1.05:
        status = "exceeds"
        delta_unit = "week" if abs(delta) == 1 else "weeks"
        message = f"Estimated duration ({likely_weeks:g} weeks) exceeds the {planned:g}-week plan by {delta:g} {delta_unit}."
    elif likely_weeks > planned * 0.9:
        status = "tight"
        message = f"Estimated duration ({likely_weeks:g} weeks) leaves little buffer against the {planned:g}-week plan."
    else:
        status = "fits"
        message = f"Estimated duration ({likely_weeks:g} weeks) fits the {planned:g}-week plan."
    return {"plannedWeeks": planned, "basis": basis, "deadlineLabel": deadline_label, "status": status, "deltaWeeks": delta, "message": message}


def constraint_fit(inputs, effort_likely, duration_likely, cost_likely, adjusted, budget, schedule):
    rate = inputs["blendedRate"]
    multiplier = 1.0 + inputs["contingency"]
    productivity = inputs["productivity"]
    ceiling = (budget.get("range") or {}).get("ceiling")

    if ceiling:
        affordable_hours = round(ceiling / (rate * multiplier), 1) if rate and multiplier else 0.0
        affordable_fp = round(affordable_hours / productivity, 1) if productivity else 0.0
        required_rate = round(ceiling / (effort_likely * multiplier), 1) if effort_likely and multiplier else None
        scope_reduction = round(max(0.0, (1 - affordable_hours / effort_likely) * 100.0), 1) if effort_likely else 0.0
        gap_amount = max(0, cost_likely - ceiling)
        if cost_likely <= ceiling:
            budget_status = "fits"
            message = (
                f"{_inr_text(ceiling)} buys about {affordable_hours:g} h ({affordable_fp:g} AFP) "
                f"at the current rate and contingency; this scope uses {effort_likely:g} h."
            )
        else:
            budget_status = "over"
            message = (
                f"{_inr_text(ceiling)} buys about {affordable_hours:g} h ({affordable_fp:g} AFP); "
                f"this scope needs {effort_likely:g} h, so cut scope by about {scope_reduction:g}%. "
                f"Raise the budget by {_inr_text(gap_amount)} or reduce scope."
            )
        budget_fit = {
            "status": budget_status,
            "ceiling": ceiling,
            "affordableHours": affordable_hours,
            "currentHours": effort_likely,
            "affordableAdjustedFp": affordable_fp,
            "currentAdjustedFp": adjusted,
            "requiredRate": required_rate,
            "scopeReductionPct": scope_reduction,
            "gapAmount": gap_amount,
            "message": message,
        }
    else:
        budget_status = budget.get("status", "not_stated")
        budget_fit = {
            "status": budget_status,
            "ceiling": None,
            "affordableHours": None,
            "currentHours": effort_likely,
            "affordableAdjustedFp": None,
            "currentAdjustedFp": adjusted,
            "requiredRate": None,
            "scopeReductionPct": None,
            "gapAmount": None,
            "message": {
                "conflict": "Confirm which budget applies before fitting scope.",
                "unparsed": "The budget could not be read as a number.",
                "no_ceiling": "The budget is stated as a minimum, so there is no ceiling to fit.",
            }.get(budget_status, "No budget ceiling was confirmed."),
        }

    planned = float(schedule.get("plannedWeeks") or 0)
    available_weekly = round(inputs["teamSize"] * inputs["hoursPerWeek"], 1)
    if planned > 0:
        required_weekly = round(effort_likely / planned, 1)
        required_team = round(required_weekly / inputs["hoursPerWeek"], 1) if inputs["hoursPerWeek"] else None
        suggested_team = min(50.0, max(0.5, math.ceil((required_team or 0) * 2) / 2))
        gap_weeks = round(duration_likely - planned, 1)
        schedule_status = schedule.get("status")
        if schedule_status == "exceeds":
            schedule_status = "over"
        week_label = "week" if planned == 1 else "weeks"
        if schedule_status == "over":
            message = (
                f"{planned:g} {week_label} needs {required_weekly:g} h/week; you have {available_weekly:g} h/week "
                f"with {inputs['teamSize']:g} {'person' if inputs['teamSize'] == 1 else 'people'}. "
                f"Add about {suggested_team - inputs['teamSize']:g} more people or extend by {gap_weeks:g} weeks."
            )
        elif schedule_status == "tight":
            message = (
                f"{planned:g} {week_label} needs {required_weekly:g} h/week; you have {available_weekly:g} h/week. "
                f"At {inputs['teamSize']:g} {'person' if inputs['teamSize'] == 1 else 'people'}, the plan is tight."
            )
        else:
            message = (
                f"{planned:g} {week_label} needs {required_weekly:g} h/week; you have {available_weekly:g} h/week "
                f"with {inputs['teamSize']:g} {'person' if inputs['teamSize'] == 1 else 'people'}."
            )
        schedule_fit = {
            "status": schedule_status,
            "plannedWeeks": planned,
            "currentWeeks": duration_likely,
            "requiredWeeklyHours": required_weekly,
            "availableWeeklyHours": available_weekly,
            "requiredTeamSize": required_team,
            "suggestedTeamSize": suggested_team,
            "currentTeamSize": inputs["teamSize"],
            "gapWeeks": gap_weeks,
            "message": message,
        }
    else:
        schedule_fit = {
            "status": "no_baseline",
            "plannedWeeks": 0,
            "currentWeeks": duration_likely,
            "requiredWeeklyHours": None,
            "availableWeeklyHours": available_weekly,
            "requiredTeamSize": None,
            "suggestedTeamSize": None,
            "currentTeamSize": inputs["teamSize"],
            "gapWeeks": None,
            "message": "No deadline baseline was confirmed.",
        }

    return {"budget": budget_fit, "schedule": schedule_fit}


def build_estimate(request_text, category, analysis, answers, request_answers=None, assumptions=None):
    category = category if category in PRODUCTIVITY_HOURS_PER_FP else "website"
    analysis = analysis if isinstance(analysis, dict) else {}
    answers = answers if isinstance(answers, dict) else {}
    request_answers = request_answers if isinstance(request_answers, dict) else {}
    signals = derive_signals(category, request_text, analysis, answers, request_answers)
    components = build_components(category, signals)

    counts = []
    for kind in WEIGHTS:
        rows = [component for component in components if component["type"] == kind]
        counts.append({
            "type": kind,
            "label": TYPE_LABELS[kind],
            "low": sum(1 for row in rows if row["complexity"] == "low"),
            "average": sum(1 for row in rows if row["complexity"] == "average"),
            "high": sum(1 for row in rows if row["complexity"] == "high"),
            "subtotal": sum(row["weight"] for row in rows),
        })
    unadjusted = sum(component["weight"] for component in components)
    drivers = _top_drivers(components, unadjusted)
    gsc = _vaf_ratings(category, signals)
    tdi = sum(item["rating"] for item in gsc)
    vaf = round(0.65 + 0.01 * tdi, 2)
    adjusted = round(unadjusted * vaf, 2)

    inputs = normalize_assumptions(category, assumptions)
    productivity = inputs["productivity"]
    capacity = inputs["teamSize"] * inputs["hoursPerWeek"]
    effort_low = round(adjusted * productivity * EFFORT_LOW_FACTOR, 1)
    effort_likely = round(adjusted * productivity, 1)
    effort_high = round(adjusted * productivity * EFFORT_HIGH_FACTOR, 1)
    duration_low = round(effort_low / capacity, 1)
    duration_likely = round(effort_likely / capacity, 1)
    duration_high = round(effort_high / capacity, 1)
    multiplier = 1.0 + inputs["contingency"]
    cost_low = _round_nearest_hundred(effort_low * inputs["blendedRate"] * multiplier)
    cost_likely = _round_nearest_hundred(effort_likely * inputs["blendedRate"] * multiplier)
    cost_high = _round_nearest_hundred(effort_high * inputs["blendedRate"] * multiplier)

    budget = budget_check(request_text, analysis, signals["fields"], cost_likely)
    schedule = schedule_check(request_text, category, answers, request_answers, duration_likely)
    fit = constraint_fit(inputs, effort_likely, duration_likely, cost_likely, adjusted, budget, schedule)
    readiness = rules.compute_readiness(category, analysis, answers, request_answers)
    score = readiness.get("score", 0)
    vague_count = signals["vague_count"]
    if score >= 85 and vague_count <= 1:
        level = "high"
        note = "Most essential decisions are made; validate the inputs with the delivery team."
    elif score >= 60:
        level = "medium"
        note = "Some decisions are open; expect the range to move until they are confirmed."
    else:
        level = "low"
        note = "Several essential decisions are open; treat the range as a placeholder until scope is confirmed."

    assumptions_out = [
        f"Blended rate: {_inr_text(inputs['blendedRate'])} per hour for delivery effort.",
        f"Productivity: {productivity:g} hours per adjusted function point ({category}).",
        f"Capacity: {inputs['teamSize']:g} {'person' if inputs['teamSize'] == 1 else 'people'} × {inputs['hoursPerWeek']:g} hours/week = {capacity:g} hours/week.",
        f"Contingency: {inputs['contingency'] * 100:g}% applied across the range.",
        f"Effort range uses {int(EFFORT_LOW_FACTOR * 100)}% (low) and {int(EFFORT_HIGH_FACTOR * 100)}% (high) of likely effort; cost follows the same factors.",
        f"Function points: {unadjusted} unadjusted × VAF {vaf} = {adjusted} adjusted function points.",
        "Function point components are triggered by confirmed request statements or explicit answers; uncertain features are not counted.",
        "Timeline is indicative and assumes content, feedback and decisions arrive on time.",
        "This is a planning estimate, not a quotation or fixed-price offer.",
    ]
    exclusions = [
        "Taxes (e.g. GST) and payment gateway charges.",
        "Third-party subscriptions, licences, hosting and domain fees.",
        "Content creation, photography and copywriting unless explicitly answered as included.",
        "Work outside the described scope or requested after sign-off.",
    ]

    return {
        "method": "Function Point Analysis (IFPUG-style)",
        "currency": "INR",
        "disclaimer": "Indicative planning estimate, not a quotation. Validate scope and assumptions with the delivery team.",
        "formula": "AFP = UFP × VAF; Effort = AFP × productivity; Duration = Effort ÷ (team × hours/week); Cost = Effort × rate × (1 + contingency)",
        "inputs": inputs,
        "functionPoints": {
            "unadjusted": unadjusted,
            "vaf": vaf,
            "adjusted": adjusted,
            "components": components,
            "counts": counts,
            "drivers": drivers,
        },
        "tdi": tdi,
        "gsc": gsc,
        "effort": {"low": effort_low, "likely": effort_likely, "high": effort_high, "unit": "hours"},
        "duration": {
            "low": duration_low,
            "likely": duration_likely,
            "high": duration_high,
            "unit": "weeks",
            "teamSize": inputs["teamSize"],
            "hoursPerWeek": inputs["hoursPerWeek"],
            "capacity": capacity,
        },
        "cost": {
            "low": cost_low,
            "likely": cost_likely,
            "high": cost_high,
            "currency": "INR",
            "blendedRate": inputs["blendedRate"],
            "contingency": inputs["contingency"],
        },
        "budget": budget,
        "schedule": schedule,
        "fit": fit,
        "confidence": {"level": level, "score": score, "note": note},
        "assumptions": assumptions_out,
        "exclusions": exclusions,
    }
