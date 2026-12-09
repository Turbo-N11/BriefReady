import re

from questions import all_questions

VAGUE_TERMS = [
    ("modern", "Style preference is undefined - no concrete visual direction given."),
    ("simple", "Scope and feature depth are undefined - 'simple' means different things to different people."),
    ("clean", "Design quality is subjective here - no measurable design target."),
    ("nice", "No concrete acceptance criteria for 'nice'."),
    ("good", "No concrete acceptance criteria for 'good'."),
    ("polished", "No defined bar for 'polished'."),
    ("sleek", "Style preference is undefined - needs a reference or asset."),
    ("user friendly", "No usability target or user type defined."),
    ("intuitive", "No usability target or test method defined."),
    ("fast", "No measurable performance or delivery target."),
    ("quickly", "No deadline or schedule was stated."),
    ("asap", "No deadline or priority order was stated."),
    ("basic", "Unclear what is included in 'basic'."),
    ("something like", "Reference is vague - the exact feature set is not stated."),
    ("like amazon", "Reference needs concrete features to copy."),
    ("etc", "Open-ended scope - unlisted items are not defined."),
    ("and more", "Open-ended scope - unlisted items are not defined."),
    ("whatever", "Decision is left open - needs an explicit owner."),
    ("some", "Quantity or scope is not specified."),
    ("few", "Quantity is not specified."),
]

CATEGORY_SIGNALS = {
    "website": ["website", "web site", "site", "landing page", "homepage", "web page", "blog", "cms", "seo", "domain", "hosting", "responsive", "webshop", "e-commerce site"],
    "app": ["app", "application", "mobile", "ios", "android", "react native", "flutter", "dashboard", "database", "api", "users can", "login", "sign up", "push notification", "app store"],
    "service": ["service", "consulting", "consultant", "audit", "review", "strategy", "workshop", "training", "copywriting", "report", "retainer", "deliverable", "package", "agency"],
}

FEATURE_KEYWORDS = [
    (("contact form", "form"), "deliverable", "A contact form is explicitly requested."),
    (("login", "sign up", "authentication", "accounts"), "feature", "User accounts are explicitly requested."),
    (("payment", "checkout", "billing"), "feature", "Payments are explicitly requested."),
    (("booking", "calendar", "scheduling", "appointment"), "feature", "Booking capability is explicitly requested."),
    (("blog", "articles", "posts"), "feature", "A blog or article section is explicitly requested."),
    (("search", "filter"), "feature", "Search or filtering is explicitly requested."),
    (("cms", "admin panel", "content management"), "feature", "A content management capability is explicitly requested."),
    (("api", "integration", "webhook"), "constraint", "An integration is explicitly requested."),
    (("analytics", "tracking"), "feature", "Analytics are explicitly requested."),
    (("portfolio", "gallery"), "deliverable", "A portfolio or gallery is explicitly requested."),
    (("shop", "store", "product page", "e-commerce"), "deliverable", "Commerce capability is explicitly requested."),
]

DATE_PATTERNS = [
    r"\b(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\s+\d{1,2}(?:st|nd|rd|th)?(?:,?\s+\d{4})?\b",
    r"\b\d{4}-\d{2}-\d{2}\b",
    r"\b\d{1,2}/\d{1,2}/\d{2,4}\b",
    r"\b(?:next|this)\s+(?:week|month|monday|tuesday|wednesday|thursday|friday|saturday|sunday)\b",
    r"\b(?:in|within|by)\s+\d+\s+(?:days?|weeks?|months?)\b",
    r"\b(?:as soon as possible|asap|urgent|immediately)\b",
]

RESPONSIBILITY_PATTERN = re.compile(
    r"\b(i|we|you|they|client|customer|team|builder|developer)\s+(will|shall|can|need to|have to|must|provide|supply|send|write|approve|handle|own)\b",
    re.IGNORECASE,
)

PAGE_PATTERN = re.compile(r"\b(\d+)\s*(pages?|screens?|sections?|views?|steps?)\b", re.IGNORECASE)

BUDGET_PATTERN = re.compile(
    r"(?i)\b(budget|cost|price|pricing|spend|fee|investment|affordable|up to|under|below|maximum|max)\b[^.!?\n]{0,60}?(\$\s?\d[\d,]*(?:\.\d+)?\s*[kKmM]?|\d[\d,]*(?:\.\d+)?\s*[kKmM]?)"
)
BUDGET_RANGE_PATTERN = re.compile(
    r"(?i)\b(budget|cost|price|pricing|spend|fee|investment)\b[^.!?\n]{0,60}?(\d[\d,]*(?:\.\d+)?\s*(?:-|–|to)\s*\$?\d[\d,]*(?:\.\d+)?\s*[kKmM]?)"
)
CURRENCY_PATTERN = re.compile(r"\$\s?\d[\d,]*(?:\.\d+)?\s*[kKmM]?")
AMOUNT_PATTERN = re.compile(r"\d[\d,]*(?:\.\d+)?\s*[kKmM]?")
CONTENT_OWNER_PATTERN = re.compile(r"(?i)\b(i|we|client|you)\b[^.!?\n]{0,60}\b(provide|send|supply|write|give)\b[^.!?\n]{0,60}\b(text|content|copy|images?|logo|photos?)\b")


def detect_category(text):
    lowered = text.lower()
    scores = {}
    for category, signals in CATEGORY_SIGNALS.items():
        scores[category] = sum(len(re.findall(r"\b" + re.escape(signal) + r"\b", lowered)) for signal in signals)
    best = max(scores, key=lambda key: scores[key])
    total = sum(scores.values())
    if total == 0 or scores[best] == 0:
        return "website", "low"
    if scores[best] >= 2 and scores[best] > total / 2:
        return best, "high"
    return best, "medium"


def split_sentences(text):
    parts = re.split(r"(?<=[.!?])\s+|\n+|\s*[;•]\s*", text)
    return [part.strip() for part in parts if len(part.strip()) >= 3]


def find_vague(text):
    found = []
    seen = set()
    for term, reason in VAGUE_TERMS:
        for match in re.finditer(r"\b" + re.escape(term) + r"\b", text, re.IGNORECASE):
            phrase = match.group(0)
            key = (term, phrase.lower())
            if key not in seen:
                seen.add(key)
                found.append({"term": term, "quote": phrase, "reason": reason})
    return found


def find_dates(text):
    found = []
    for pattern in DATE_PATTERNS:
        for match in re.finditer(pattern, text, re.IGNORECASE):
            if match.group(0) not in found:
                found.append(match.group(0))
    return found


def normalize_amount(amount):
    if len(AMOUNT_PATTERN.findall(amount)) > 1:
        return amount.strip()
    token = amount.strip().replace(",", "").replace("$", "").replace(" ", "")
    multiplier = 1
    if token[-1:].lower() == "k":
        multiplier = 1000
        token = token[:-1]
    elif token[-1:].lower() == "m":
        multiplier = 1000000
        token = token[:-1]
    try:
        value = float(token) * multiplier
    except ValueError:
        return amount.strip()
    return str(int(value)) if value == int(value) else str(value)


def find_budgets(text):
    found = []
    seen = set()
    seen_values = set()
    for pattern in (BUDGET_RANGE_PATTERN, BUDGET_PATTERN, CURRENCY_PATTERN):
        for match in re.finditer(pattern, text):
            phrase = match.group(0).strip()
            amounts = AMOUNT_PATTERN.findall(phrase)
            if not amounts or phrase.lower() in seen:
                continue
            if any(phrase.lower() in old["quote"].lower() or old["quote"].lower() in phrase.lower() for old in found):
                continue
            seen.add(phrase.lower())
            if len(amounts) > 1:
                value = phrase[phrase.find(amounts[0]):].strip()
            else:
                value = normalize_amount(amounts[-1])
            if value in seen_values:
                continue
            seen_values.add(value)
            found.append({"quote": phrase, "value": value})
    return found


def extract_signals(text):
    vague = find_vague(text)
    return {
        "vagueTerms": vague,
        "budgets": find_budgets(text),
        "dates": find_dates(text),
        "numbers": [match.group(0) for match in re.finditer(r"\b\d+\b", text)][:20],
        "urls": [match.group(0) for match in re.finditer(r"https?://[^\s]+", text)][:10],
        "emails": [match.group(0) for match in re.finditer(r"[\w.+-]+@[\w-]+\.[\w.]+", text)][:10],
    }


def question_id(category, field):
    for question in all_questions(category):
        if question["field"] == field or question["id"] == field:
            return question["id"]
    return None


def field_for_question(category, question_key):
    for question in all_questions(category):
        if question["id"] == question_key or question["field"] == question_key:
            return question["field"]
    return question_key


def suggested_answers(text, category):
    found = {}

    def set_answer(field, value):
        key = question_id(category, field)
        if key:
            found[key] = value

    lowered = text.lower()
    budgets = find_budgets(text)
    if budgets:
        set_answer("budget", budgets[0]["value"])

    page_match = PAGE_PATTERN.search(text)
    if page_match:
        set_answer("pageCount", page_match.group(0))

    real_dates = [date for date in find_dates(text) if not re.match(r"(?i)(asap|as soon as possible|urgent|immediately)", date)]
    if real_dates:
        set_answer("deadline", real_dates[0])

    if re.search(r"\bios\b", lowered) and re.search(r"\bandroid\b", lowered):
        set_answer("platform", "iOS + Android")
    elif re.search(r"\bios\b", lowered):
        set_answer("platform", "iOS only")
    elif re.search(r"\bandroid\b", lowered):
        set_answer("platform", "Android only")

    if CONTENT_OWNER_PATTERN.search(text):
        set_answer("contentOwner", "Client provides everything")

    if re.search(r"\b(no|without|don't need|do not need)\b[^.!?\n]{0,30}\b(login|account|payment|cms)\b", lowered):
        set_answer("auth", "No login needed")

    feature_map = [
        ("contact form", "Contact form"),
        ("booking", "Booking / calendar"),
        ("blog", "Blog"),
        ("payment", "E-commerce / checkout"),
        ("search", "Search"),
        ("login", "Login / accounts"),
    ]
    features = [label for phrase, label in feature_map if phrase in lowered]
    if features:
        set_answer("features", ", ".join(features))

    named_pages = [name for name in ("home", "about", "contact") if re.search(r"\b" + name + r"\b", lowered)]
    if len(named_pages) >= 2:
        set_answer("pageList", " + ".join(name.title() for name in named_pages))

    if re.search(r"\b(sell|sales|shop|store|products)\b", lowered):
        set_answer("goal", "Online sales")
    elif re.search(r"\b(leads?|enquiries|inquiries|get clients)\b", lowered):
        set_answer("goal", "Lead generation")
    return found


def deterministic_analyze(text, category):
    points = []
    seen = set()

    def add(label, kind, point_text, quote, rationale, priority="medium"):
        key = (label, point_text.lower())
        if key in seen:
            return
        seen.add(key)
        points.append({
            "id": f"p{len(points) + 1}",
            "label": label,
            "kind": kind,
            "text": point_text,
            "quote": quote,
            "rationale": rationale,
            "priority": priority,
        })

    for sentence in split_sentences(text):
        lowered = sentence.lower()
        for keywords, kind, rationale in FEATURE_KEYWORDS:
            if any(keyword in lowered for keyword in keywords):
                add("confirmed", kind, sentence, sentence, rationale, "high")

        page_match = PAGE_PATTERN.search(sentence)
        if page_match:
            add("confirmed", "deliverable", sentence, sentence, "A page, screen or section count is explicitly stated.", "high")

        if find_dates(sentence):
            add("confirmed", "date", sentence, sentence, "A date or time box is explicitly stated.", "high")

        if RESPONSIBILITY_PATTERN.search(sentence):
            add("confirmed", "responsibility", sentence, sentence, "An owner or responsibility is explicitly stated.", "medium")

        if re.search(r"\b(must|need[s]?|required|should|has to|have to)\b", lowered):
            add("confirmed", "constraint", sentence, sentence, "A requirement is explicitly stated.", "medium")

    for budget in find_budgets(text):
        add("confirmed", "constraint", f"A budget of {budget['value']} is stated in the request.", budget["quote"], "The budget is written in the request.", "high")

    for item in find_vague(text):
        add("unclear", "scope", item["reason"], item["quote"], f"Vague term found: '{item['term']}'.", "high")

    suggested = suggested_answers(text, category)
    questions = all_questions(category)
    high_questions = [q for q in questions if q["priority"] == "high"]
    other_questions = [q for q in questions if q["priority"] != "high"]
    ordered = [q for q in high_questions if q["field"] == "budget"] + [q for q in high_questions if q["field"] != "budget"] + other_questions
    uncovered = [q for q in ordered if q["id"] not in suggested]
    for question in uncovered[:9]:
        add("missing", "decision", question["text"], None, f"Not settled in the request: {question['hint']}", question["priority"])

    client_questions = []
    for question in uncovered[:7]:
        client_questions.append({
            "id": question["id"],
            "text": question["text"],
            "reason": question["hint"],
            "priority": question["priority"],
        })

    short_fields = {
        "budget": "the budget",
        "pageCount": "the page count",
        "deadline": "the deadline",
        "contentOwner": "who provides the content",
        "platform": "the platform",
        "auth": "the login approach",
    }
    stated = [point["text"] for point in points if point["label"] == "confirmed"][:3]
    missing = sum(1 for point in points if point["label"] == "missing")
    parts = [f"You're after a {category}."]
    if stated:
        parts.append("Here is what you already said: " + " ".join(stated))
    if suggested:
        parts.append("That settles " + ", ".join(short_fields.get(field_for_question(category, key), field_label(category, key)) for key in suggested) + ".")
    if missing:
        parts.append(f"There are {missing} decisions left before the brief is ready.")
    summary = " ".join(parts)

    return {
        "category": category,
        "summary": summary,
        "points": points,
        "questions": client_questions,
        "suggestedAnswers": suggested,
    }


def field_label(category, field):
    for question in all_questions(category):
        if question["field"] == field or question["id"] == field:
            return question["text"]
    return field


def deterministic_srs(request_text, category, analysis, answers, request_answers=None):
    points = analysis.get("points", [])
    request_answers = request_answers or {}
    confirmed = [point for point in points if point.get("label") == "confirmed"]
    confirmed_with_source = [{**point, "source": "Original request", "criteria": [point["text"]]} for point in confirmed]
    answered = []
    covered_text = " ".join(point["text"].lower() for point in confirmed)
    for field, value in answers.items():
        if not value or not value.strip() or value.strip().lower() in ("not decided yet", "not sure", "no fixed date", "no", "not discussed", "not specified"):
            continue
        if value.strip().lower() in covered_text:
            continue
        if field_for_question(category, field) == "contentOwner" and any(point.get("kind") == "responsibility" for point in confirmed):
            continue
        if field_for_question(category, field) == "deadline" and any(point.get("kind") == "date" for point in confirmed):
            continue
        if field_for_question(category, field) == "pageCount" and any(point.get("kind") == "deliverable" and PAGE_PATTERN.search(point["text"]) for point in confirmed):
            continue
        answered.append({
            "id": f"a{len(answered) + 1}",
            "text": f"{field_label(category, field)} Answer: {value}",
            "source": "Original request" if field in request_answers else "Client answer",
            "priority": "high",
            "criteria": [value],
        })
    answered_questions = {field_label(category, field) for field, value in answers.items() if value and value.strip()}
    unresolved = [
        {"id": f"u{index + 1}", "text": point["text"], "source": "To be confirmed", "priority": point.get("priority", "medium"), "criteria": ["Answer required before this can be estimated."]}
        for index, point in enumerate(points)
        if point.get("label") in ("unclear", "missing") and point["text"] not in answered_questions
    ][:12]

    def items(source_items, id_prefix):
        return [
            {
                "id": f"{id_prefix}-{index + 1:03d}",
                "text": item["text"],
                "source": item["source"],
                "priority": item.get("priority", "medium"),
                "criteria": item.get("criteria", []),
            }
            for index, item in enumerate(source_items)
        ]

    def renumber(source_items, prefix, section_id):
        return [{**item, "id": f"{prefix}-{section_id}-{index + 1:03d}"} for index, item in enumerate(source_items)]

    confirmed_items = items(confirmed_with_source, "FR")
    answer_items = items(answered, "FR")
    functional = confirmed_items + answer_items
    if not functional:
        functional = [{"id": "FR-001", "text": "No functional requirement is confirmed in the source request.", "source": "To be confirmed", "priority": "high", "criteria": ["Client to supply the required functionality."]}]

    def functional_in(section_id, limit=None):
        selected = functional if limit is None else functional[:limit]
        return renumber(selected, "FR", section_id)

    def unresolved_in(section_id, selected=None, limit=None):
        source = unresolved if selected is None else selected
        if limit is not None:
            source = source[:limit]
        return renumber(source, "DC", section_id)

    def matches(collection, words):
        return [item for item in collection if any(word in item["text"].lower() for word in words)]

    sections = [
        {"id": "1", "heading": "1. Introduction", "paragraphs": [f"Source request (verbatim): {request_text}"], "items": []},
        {"id": "2", "heading": "2. Scope and Objectives", "paragraphs": [analysis.get("summary", "")], "items": functional_in("2", 6)},
        {"id": "3", "heading": "3. Stakeholders and Responsibilities", "paragraphs": ["Roles below are based only on statements in the request or explicit client answers."], "items": renumber([point for point in confirmed_with_source if point.get("kind") == "responsibility"], "ST", "3")},
        {"id": "4", "heading": "4. Functional Requirements", "paragraphs": ["Each requirement is sourced. Nothing is added without evidence."], "items": functional_in("4")},
        {"id": "5", "heading": "5. Non-Functional Requirements", "paragraphs": ["Quality attributes cannot be inferred from vague wording; unresolved targets remain To be confirmed."], "items": unresolved_in("5", limit=6)},
        {"id": "6", "heading": "6. Information Architecture and Screens", "paragraphs": ["Page and screen inventory is limited to what was stated or answered."], "items": renumber(matches(functional, ("page", "screen", "section", "flow", "journey")), "IA", "6")},
        {"id": "7", "heading": "7. Content Requirements", "paragraphs": ["Content ownership, format and supply dates must be agreed before production."], "items": unresolved_in("7", matches(unresolved, ("content", "language", "image", "text")))},
        {"id": "8", "heading": "8. Design Constraints", "paragraphs": ["Design decisions must reference an approved style, brand assets or a concrete reference."], "items": unresolved_in("8", matches(unresolved, ("style", "brand", "design", "theme", "device")))},
        {"id": "9", "heading": "9. Data, APIs and Integrations", "paragraphs": ["Data entities and external services must be listed before architecture is chosen."], "items": renumber(matches(functional, ("api", "database", "integration", "data", "login")), "DA", "9")},
        {"id": "10", "heading": "10. Constraints and Assumptions Log", "paragraphs": ["No assumption is treated as a fact. Unsettled items are listed as open decisions."], "items": unresolved_in("10")},
        {"id": "11", "heading": "11. Acceptance Criteria and Definition of Done", "paragraphs": ["Sign-off is based on the criteria in each requirement plus the client checklist below."], "items": functional_in("11", 5)},
        {"id": "12", "heading": "12. Timeline and Milestones", "paragraphs": ["Only dates present in the request or given as answers are recorded."], "items": renumber(matches(functional + unresolved, ("deadline", "date")), "TM", "12")},
        {"id": "13", "heading": "13. Budget and Commercial Constraints", "paragraphs": ["Budget is recorded only when stated in the request or given as a client answer."], "items": renumber(matches(functional + unresolved, ("budget", "cost", "price", "fee", "commercial")), "BG", "13")},
        {"id": "14", "heading": "14. Out of Scope", "paragraphs": ["Nothing is excluded implicitly. Any exclusion must be an explicit client decision."], "items": []},
        {"id": "15", "heading": "15. Open Questions - To be Confirmed", "paragraphs": ["Send these to the client before work starts."], "items": unresolved_in("15", limit=10)},
    ]

    return {
        "title": f"{category.title()} project brief",
        "subtitle": "Generated from a single request. Confirmed facts are sourced; everything else is To be confirmed.",
        "summary": analysis.get("summary", ""),
        "sections": sections,
        "checklist": [{"id": f"d{index + 1:03d}", "text": item["text"], "source": item["source"], "priority": item["priority"], "criteria": item["criteria"], "done": False} for index, item in enumerate((confirmed_items + answer_items)[:12])],
        "clientQuestions": [question["text"] for question in analysis.get("questions", [])],
        "assumptions": [],
    }
