"""Deterministic (offline) analysis and SRS generation for BriefReady.

Principle kept from the original design: nothing is invented. Every statement is
traceable to the request, an explicit client answer, or is marked To be confirmed.
"""
import re
from datetime import date

from language import is_english, normalize
from questions import all_questions

PRODUCT = {"website": "The website", "app": "The application", "service": "The service engagement"}

UNDECIDED_VALUES = {
    "not decided yet", "not sure yet", "not sure", "not specified", "not discussed",
    "i'll decide later", "i\u2019ll decide later", "decide later", "tbd", "unknown",
}


def is_undecided(value):
    return not value or not str(value).strip() or str(value).strip().lower() in UNDECIDED_VALUES


# --------------------------------------------------------------------------- vague terms
# (term, reason, SRS section the open item belongs to)
VAGUE_TERMS = [
    ("modern", "Style preference is undefined - no concrete visual direction given.", "8"),
    ("simple", "Scope and feature depth are undefined - 'simple' means different things to different people.", "4"),
    ("clean", "Design quality is subjective here - no measurable design target.", "8"),
    ("nice", "No concrete acceptance criteria for 'nice'.", "8"),
    ("good", "No concrete acceptance criteria for 'good'.", "11"),
    ("polished", "No defined bar for 'polished'.", "8"),
    ("sleek", "Style preference is undefined - needs a reference or asset.", "8"),
    ("cool", "Style preference is undefined - needs a reference or asset.", "8"),
    ("premium", "No concrete visual or quality target for 'premium'.", "8"),
    ("professional", "No concrete visual or quality target for 'professional'.", "8"),
    ("high quality", "No measurable quality bar was stated.", "11"),
    ("user friendly", "No usability target or user type defined.", "5"),
    ("intuitive", "No usability target or test method defined.", "5"),
    ("fast", "No measurable performance or delivery target.", "5"),
    ("robust", "No measurable reliability target.", "5"),
    ("scalable", "No expected load or growth figure was stated.", "5"),
    ("seamless", "No measurable experience target.", "5"),
    ("flexible", "Unclear what must be configurable.", "4"),
    ("quickly", "No deadline or schedule was stated.", "12"),
    ("soon", "No deadline or schedule was stated.", "12"),
    ("asap", "No deadline or priority order was stated.", "12"),
    ("urgent", "No deadline or priority order was stated.", "12"),
    ("basic", "Unclear what is included in 'basic'.", "4"),
    ("something like", "Reference is vague - the exact feature set is not stated.", "4"),
    ("like (?:amazon|netflix|uber|airbnb|facebook|instagram|tiktok|shopify)", "Reference needs concrete features to copy.", "4"),
    ("etc", "Open-ended scope - unlisted items are not defined.", "4"),
    ("and more", "Open-ended scope - unlisted items are not defined.", "4"),
    ("whatever", "Decision is left open - needs an explicit owner.", "10"),
    ("a few", "Quantity is not specified.", "2"),
    ("a couple of", "Quantity is not specified.", "2"),
    ("several", "Quantity is not specified.", "2"),
    ("thing", "The item is not named - 'thing' hides the actual deliverable.", "2"),
    ("something", "The item is not named - 'something' hides the actual deliverable.", "2"),
    ("anything", "The item is not named - 'anything' hides the actual deliverable.", "2"),
    ("stuff", "The item is not named - 'stuff' hides the actual deliverable.", "2"),
]
# Terms in the table above that are already regexes must not be escaped.
_REGEX_TERMS = {"like (?:amazon|netflix|uber|airbnb|facebook|instagram|tiktok|shopify)"}

CATEGORY_SIGNALS = {
    "website": ["website", "web site", "site", "landing page", "homepage", "web page", "blog", "cms", "seo", "domain", "hosting", "responsive", "webshop", "e-commerce site", "online shop", "online store", "web shop", "storefront", "product catalogue", "product catalog", "sell online", "selling online"],
    "app": ["app", "application", "mobile", "ios", "android", "react native", "flutter", "dashboard", "database", "api", "users can", "login", "sign up", "push notification", "app store"],
    "service": ["service", "consulting", "consultant", "audit", "review", "strategy", "workshop", "training", "copywriting", "report", "retainer", "deliverable", "package", "agency"],
}

# (key, words, kind, label used in text, SRS statement template)
FEATURES = [
    ("contact_form", ("contact form", "enquiry form", "inquiry form"), "deliverable", "a contact form", "{P} shall include a contact form."),
    ("form", ("form", "forms"), "deliverable", "a form", "{P} shall include the form(s) mentioned in the request."),
    ("auth", ("login", "log in", "sign up", "signup", "sign in", "authentication", "user accounts", "accounts"), "feature", "user accounts / sign-in", "{P} shall provide user accounts and sign-in."),
    ("payments", ("payment", "payments", "checkout", "billing", "subscription", "subscriptions"), "feature", "payments or billing", "{P} shall support payments or billing as described in the request."),
    ("booking", ("booking", "bookings", "calendar", "scheduling", "appointment", "appointments", "reservation", "reservations"), "feature", "booking or scheduling", "{P} shall provide booking or scheduling."),
    ("blog", ("blog", "articles", "news section"), "feature", "a blog or article section", "{P} shall include a blog or article section."),
    ("search", ("search", "filter", "filters", "filtering"), "feature", "search or filtering", "{P} shall provide search or filtering."),
    ("cms", ("cms", "admin panel", "admin dashboard", "admin area", "content management"), "feature", "a content management capability", "{P} shall provide a content management capability."),
    ("integration", ("api", "apis", "integration", "integrations", "webhook", "webhooks", "third-party", "third party"), "integration", "an external integration", "{P} shall integrate with the external service(s) named in the request."),
    ("analytics", ("analytics", "tracking"), "feature", "analytics", "{P} shall include analytics or tracking."),
    ("portfolio", ("portfolio", "gallery", "case studies"), "deliverable", "a portfolio or gallery", "{P} shall include a portfolio or gallery."),
    ("commerce", ("online store", "web store", "webshop", "e-commerce", "ecommerce", "online shop", "online order", "online orders", "order online", "orders online", "sell online", "selling online", "storefront", "product page", "product pages", "product catalog", "product catalogue", "shopping cart"), "deliverable", "e-commerce capability", "{P} shall provide e-commerce capability."),
    ("notifications", ("notification", "notifications", "push notification", "reminders", "email alerts"), "feature", "notifications", "{P} shall send notifications or reminders."),
    ("dashboard", ("dashboard", "dashboards"), "feature", "a dashboard", "{P} shall include a dashboard."),
    ("upload", ("upload", "uploads", "file upload"), "feature", "file upload", "{P} shall let users upload files."),
    ("chat", ("chat", "messaging"), "feature", "chat or messaging", "{P} shall provide chat or messaging."),
    ("multilingual", ("multilingual", "multi-language", "bilingual", "translation", "translations"), "feature", "multiple languages", "{P} shall support more than one language."),
    ("newsletter", ("newsletter", "mailing list", "email signup"), "feature", "a newsletter sign-up", "{P} shall include a newsletter sign-up."),
    ("maps", ("map", "maps", "store locator"), "feature", "maps or locations", "{P} shall include maps or a location finder."),
]
FEATURE_BY_KEY = {entry[0]: entry for entry in FEATURES}

PLATFORMS = [
    ("ios", r"\bios\b", "iOS"),
    ("android", r"\bandroid\b", "Android"),
    ("pwa", r"\bpwa\b|progressive web app", "a progressive web app"),
    ("web", r"\bweb[\s-]?app\b|\bweb[\s-]based\b|\bbrowser\b", "the web"),
    ("cross", r"\breact native\b|\bflutter\b", "a cross-platform framework"),
]
PLATFORM_UNCERTAIN = re.compile(r"\b(?:maybe|perhaps|possibly|might|later|eventually|future|phase\s*2|nice[\s-]to[\s-]have|optional|if\s+possible|not\s+sure)\b", re.I)

CONTACT_METHODS = [
    ("phone", r"\b(?:calls?[\s-]+only|phone[\s-]+calls?|phone[\s-]+enquir(?:y|ies)|phone[\s-]+inquir(?:y|ies)|telephone|call\s+us|by\s+phone)\b", "phone calls"),
    ("email", r"\b(?:email[\s-]+only|by\s+email|email[\s-]+enquir(?:y|ies)|email[\s-]+inquir(?:y|ies))\b", "email enquiries"),
    ("whatsapp", r"\bwhatsapp\b", "WhatsApp"),
]
_CONTACT_LABEL = {key: label for key, _, label in CONTACT_METHODS}
_PLATFORM_LABEL = {key: label for key, _, label in PLATFORMS}

_MONTH = r"(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)"
_WEEKDAY = r"(?:monday|tuesday|wednesday|thursday|friday|saturday|sunday)"
DATE_PATTERNS = [
    rf"\b{_MONTH}\.?\s+\d{{1,2}}(?:st|nd|rd|th)?(?:,?\s+\d{{4}})?\b",
    rf"\b\d{{1,2}}(?:st|nd|rd|th)?\s+(?:of\s+)?{_MONTH}\b(?:,?\s+\d{{4}})?",
    rf"\b{_MONTH}\s+\d{{4}}\b",
    r"\b\d{4}-\d{2}-\d{2}\b",
    r"\b\d{1,2}/\d{1,2}/\d{2,4}\b",
    rf"\b(?:next|this)\s+(?:week|month|quarter|{_WEEKDAY})\b",
    r"\b(?:in|within|by)\s+(?:\d+|a|one|two|three|four|five|six|eight|ten|twelve)\s+(?:days?|weeks?|months?)\b",
    r"\b(?:by\s+)?(?:the\s+)?end\s+of\s+(?:the\s+)?(?:week|month|quarter|year)\b",
    r"\bq[1-4](?:\s+\d{4})?\b",
    r"\b(?:tomorrow|tonight)\b",
]

RESPONSIBILITY_PATTERN = re.compile(
    r"\b(i|we|you|they|client|customer|team|builder|developer)\s+(will|shall|can|need to|have to|must|provide|supply|send|write|approve|handle|own)\b",
    re.IGNORECASE,
)

_NUMBER_WORDS = r"one|two|three|four|five|six|seven|eight|nine|ten|twelve|fifteen|twenty"
PAGE_PATTERN = re.compile(rf"\b(\d+|{_NUMBER_WORDS})[\s-]*(pages?|screens?|sections?|views?)\b", re.IGNORECASE)
QUANTITY_PATTERN = re.compile(
    rf"\b(?P<count>\d+(?:\s*[-\u2013]\s*\d+)?|{_NUMBER_WORDS})\s+"
    r"(?P<noun>products?|items?|services?|packages?|options?|locations?|listings?|properties?|courses?|rooms?|articles?|posts?)\b",
    re.IGNORECASE,
)
CONTENT_NOUN_PATTERN = re.compile(r"\b(?:text|content|copy|copywriting|images?|pics?|pictures?|photographs?|logo|photos?|videos?|graphics?|translations?)\b", re.I)
CONTENT_ALIASES = {"pics": "images", "pictures": "images", "photos": "images", "photographs": "images"}
SURFACE_PATTERN = re.compile(
    r"\b(?:single[\s-]page site|one[\s-]page site|landing page|marketing site|brochure site|portfolio site|marketplace|web app|mobile app)\b",
    re.I,
)

# ---- money ----
_NUM = r"\d[\d,]*(?:\.\d+)?"
_CUR = r"(?:[\u20ac\u00a3\u20b9]\s?|(?:rs\.?|inr|eur|gbp|rupees?)\s?)"
_AMT = rf"{_NUM}(?:[kKmM]\b|\s?(?:lakhs?|lacs?|crores?|thousands?)\b)?"
_AMT_CUR = rf"{_CUR}{_AMT}"
_AMT_ANY = rf"(?:{_CUR})?{_AMT}"
_AMT_WORD = rf"{_AMT}\s?(?:inr|rupees|eur|gbp|euros|pounds)\b"
_UNITS = r"(?:pages?|screens?|sections?|views?|days?|weeks?|months?|years?|hours?|users?|people|items?|products?|steps?|languages?|%|percent)"
_KW = r"\b(?:budget|cost|price|pricing|spend|fee|investment|afford(?:able)?|pay)\b"
_RANGE_SEP = r"\s*(?:-|\u2013|\u2014|to)\s*"
MONEY_PATTERNS = [
    re.compile(rf"(?P<amount>{_AMT_ANY})\s*(?:ka|ki|ke)?\s*{_KW}(?!\s*(?:-|\u2013|to)\s*\d)", re.I),
    re.compile(rf"{_KW}[^.!?\n\d\u20ac\u00a3\u20b9]{{0,40}}?(?P<amount>{_AMT_ANY}{_RANGE_SEP}{_AMT_ANY})(?!\d)(?!\s*{_UNITS}\b)", re.I),
    re.compile(rf"(?P<amount>{_AMT_CUR}{_RANGE_SEP}{_AMT_ANY}|{_AMT}{_RANGE_SEP}{_AMT_CUR})", re.I),
    re.compile(rf"{_KW}[^.!?\n\d\u20ac\u00a3\u20b9]{{0,40}}?(?P<amount>{_AMT_ANY})(?!\d)(?!\s*{_UNITS}\b)(?!\s*(?:-|\u2013|to)\s*\d)", re.I),
    re.compile(rf"(?P<amount>{_AMT_CUR}|{_AMT_WORD})", re.I),
]
# the 2nd/4th patterns match only the amount, so make the amount the full match
_CONTENT_NOUNS = r"(?P<noun>text|content|copy|copywriting|images?|pics?|pictures?|photographs?|logo|photos?|videos?|graphics?|translations?)"
CONTENT_OWNER_PATTERN = re.compile(
    rf"(?i)\b(i|we|client|you)\b[^.!?\n]{{0,40}}\b(provide|send|supply|write|give|have)\b[^.!?\n]{{0,40}}\b{_CONTENT_NOUNS}\b"
)

_DESIGN_WORDS = ("logo", "brand", "colour", "colours", "color", "colors", "font", "fonts", "style", "theme", "dark mode", "layout", "look and feel", "mockup", "wireframe")
_CONTENT_WORDS = ("text", "copy", "content", "images", "photos", "translation", "wording")

NEGATION_LOOKBACK = re.compile(r"\b(?:no|without|not|never|exclud\w*|don't|dont|don\u2019t|doesn't)\b(?:[ \t]+[\w-]+){0,3}[ \t]*$", re.I)
UNCERTAIN_LOOKBACK = re.compile(
    r"\b(?:not\s+sure|unsure|maybe|perhaps|possibly|might|may|optional|later|eventually|phase\s*2|nice[\s-]to[\s-]have|if\s+possible)\b(?:[ \t]+[\w-]+){0,3}[ \t]*$",
    re.I,
)
EXCLUSION_PATTERN = re.compile(
    r"(?i)\b(?:no|without|don't need|do not need|not need|exclud(?:e|ing)|not including|not required)\b\s+(?:an?\s+|the\s+|any\s+)?"
    r"(?P<noun>login|accounts?|payments?|cms|admin(?: panel)?|blog|shops?|stores?|checkout|online orders?|online shops?|e-?commerce|webshops?|storefront|contact forms?|phone calls?|backend|database|mobile app|ios|android|translations?|multilingual|animations?|seo|hosting|maintenance|copywriting|logo|branding|design|implementation|integrations?|analytics)\b"
)


# --------------------------------------------------------------------------- helpers
def _norm(text):
    return re.sub(r"\s+", " ", text or "").strip().lower()


def _word_hits(lowered, words):
    """Return (start, end) of the first whole-word hit of any word, else None."""
    best = None
    for word in words:
        match = re.search(r"(?<![\w-])" + re.escape(word) + r"(?![\w-])", lowered)
        if match and (best is None or match.start() < best[0]):
            best = (match.start(), match.end())
    return best


def _negated(lowered, start):
    return bool(NEGATION_LOOKBACK.search(lowered[max(0, start - 30):start]))


def _uncertain(lowered, start):
    return bool(UNCERTAIN_LOOKBACK.search(lowered[max(0, start - 30):start]))


def detect_category(text):
    lowered = normalize(text).lower()
    scores = {}
    for category, signals in CATEGORY_SIGNALS.items():
        # count distinct signals, so one repeated word cannot outvote a clear project type
        scores[category] = sum(1 for signal in signals if re.search(r"\b" + re.escape(signal) + r"\b", lowered))
    best = max(scores, key=lambda key: scores[key])
    total = sum(scores.values())
    if total == 0 or scores[best] == 0:
        return "website", "low"
    if scores[best] >= 2 and scores[best] > total / 2:
        return best, "high"
    return best, "medium"


def split_sentences(text):
    parts = re.split(r"(?<=[.!?])(?<!Rs\.)(?<!rs\.)(?<!e\.g\.)(?<!i\.e\.)\s+|\n+|\s*[;\u2022]\s*", text)
    return [part.strip() for part in parts if len(part.strip()) >= 3]


def find_vague(text):
    found, seen = [], set()
    english = is_english(text)
    for sentence in split_sentences(text):
        detection = sentence if english else normalize(sentence)
        for term, reason, section in VAGUE_TERMS:
            body = term if term in _REGEX_TERMS else r"[\s-]+".join(re.escape(part) for part in term.split(" "))
            for match in re.finditer(r"\b" + body + r"\b", detection, re.IGNORECASE):
                phrase = match.group(0)
                quote = phrase if english else sentence
                key = (term, quote.lower())
                if key not in seen:
                    seen.add(key)
                    found.append({"term": term if term not in _REGEX_TERMS else phrase.lower(), "quote": quote, "reason": reason, "section": section})
    return found


def find_dates(text):
    text = normalize(text)
    spans = []
    for pattern in DATE_PATTERNS:
        for match in re.finditer(pattern, text, re.IGNORECASE):
            spans.append((match.start(), match.end()))
    spans.sort(key=lambda span: (span[0], -(span[1] - span[0])))
    kept = []
    for start, end in spans:
        if any(start >= s and end <= e for s, e in kept):
            continue
        kept = [(s, e) for s, e in kept if not (s >= start and e <= end)]
        kept.append((start, end))
    kept.sort()
    return [text[s:e] for s, e in kept]


def find_budgets(text):
    original = text
    english = is_english(text)
    text = normalize(text)
    hits = []
    for pattern in MONEY_PATTERNS:
        for match in pattern.finditer(text):
            start, end = match.span()
            if any(start < e and end > s for s, e, _ in hits):
                continue
            hits.append((start, end, match))
    hits.sort(key=lambda item: item[0])
    sentences = None if english else split_sentences(original)
    found = []
    for start, end, match in hits:
        amount = match.group("amount").strip()
        if not re.search(r"\d", amount):
            continue
        quote = match.group(0).strip()
        if sentences:
            digits = re.findall(r"\d[\d,]*", amount)
            quote = next((s for s in sentences if any(d in s for d in digits)), quote) if digits else quote
        found.append({"quote": quote, "value": amount})
    return found


def extract_signals(text):
    return {
        "vagueTerms": find_vague(text),
        "budgets": find_budgets(text),
        "dates": find_dates(text),
        "numbers": [match.group(0) for match in re.finditer(r"\b\d+\b", text)][:20],
        "urls": [match.group(0) for match in re.finditer(r"https?://[^\s]+", text)][:10],
        "emails": [match.group(0) for match in re.finditer(r"[\w.+-]+@[\w-]+\.[\w.]+", text)][:10],
    }


def find_exclusions(text):
    found, seen = [], set()
    for sentence in split_sentences(text):
        detection = normalize(sentence)
        for match in EXCLUSION_PATTERN.finditer(detection):
            noun = match.group("noun").lower()
            if noun not in seen:
                seen.add(noun)
                found.append({"noun": noun, "quote": sentence})
    return found


def _clause_around(text, start, end):
    """Return the comma/period-delimited clause containing a match."""
    left = 0
    for separator in (",", ".", ";", "\n", " with "):
        index = text.lower().rfind(separator, 0, start)
        if index != -1:
            left = max(left, index + len(separator))
    right = len(text)
    for separator in (",", ".", ";", "\n"):
        index = text.find(separator, end)
        if index != -1:
            right = min(right, index)
    clause = text[left:right].strip(" ,.;\n")
    return clause or text[start:end]


def find_platform_mentions(text):
    text = normalize(text)
    lowered = text.lower()
    mentions = []
    for key, pattern, label in PLATFORMS:
        for match in re.finditer(pattern, lowered):
            clause = _clause_around(text, match.start(), match.end())
            if _negated(lowered, match.start()):
                status = "excluded"
            elif PLATFORM_UNCERTAIN.search(clause):
                status = "uncertain"
            else:
                status = "confirmed"
            mentions.append({"key": key, "platform": label, "status": status, "quote": clause})
    return mentions


def find_platforms(text):
    """Platforms that are currently in scope; later/optional mentions are excluded."""
    seen, result = set(), []
    for mention in find_platform_mentions(text):
        if mention["status"] == "confirmed" and mention["key"] not in seen:
            seen.add(mention["key"])
            result.append((mention["key"], mention["platform"]))
    return result


def find_contact_methods(text):
    text = normalize(text)
    found, seen = [], set()
    for key, pattern, label in CONTACT_METHODS:
        for match in re.finditer(pattern, text, re.I):
            if key in seen or _negated(text.lower(), match.start()):
                continue
            seen.add(key)
            found.append({"key": key, "label": label, "quote": _clause_around(text, match.start(), match.end())})
    return found


def _amount_key(value):
    return re.sub(r"[\s,\u20ac\u00a3\u20b9]", "", str(value or "").lower())


def conflicting_budgets(text):
    values = {_amount_key(item["value"]) for item in find_budgets(text)}
    return sorted(value for value in values if value) if len(values) > 1 else []


def conflicting_page_counts(text):
    values = {re.sub(r"\s+", " ", match.group(0).strip().lower()) for match in PAGE_PATTERN.finditer(normalize(text))}
    return sorted(values) if len(values) > 1 else []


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


def field_label(category, field):
    for question in all_questions(category):
        if question["field"] == field or question["id"] == field:
            return question["text"]
    return field


def question_for(category, key):
    for question in all_questions(category):
        if question["id"] == key or question["field"] == key:
            return question
    return None


# --------------------------------------------------------------------------- suggested answers
def suggested_answers(text, category):
    found = {}

    def set_answer(field, value):
        key = question_id(category, field)
        if key:
            found[key] = value

    text = normalize(text)
    lowered = text.lower()
    budgets = find_budgets(text)
    if budgets and not conflicting_budgets(text):
        set_answer("budget", budgets[0]["value"])

    page_match = PAGE_PATTERN.search(text)
    if page_match and not conflicting_page_counts(text):
        set_answer("pageCount", page_match.group(0))

    if find_dates(text):
        set_answer("deadline", find_dates(text)[0])

    platforms = {key for key, _ in find_platforms(text)}
    if {"ios", "android"} <= platforms:
        set_answer("platform", "iOS + Android")
    elif platforms == {"ios"}:
        set_answer("platform", "iOS only")
    elif platforms == {"android"}:
        set_answer("platform", "Android only")
    elif platforms == {"web"}:
        set_answer("platform", "Web only")
    elif platforms == {"pwa"}:
        set_answer("platform", "PWA")

    if CONTENT_OWNER_PATTERN.search(text):
        nouns = sorted({CONTENT_ALIASES.get(m.group(0).lower(), m.group(0).lower()) for m in CONTENT_NOUN_PATTERN.finditer(text)})
        set_answer("contentOwner", "Client provides " + ", ".join(nouns))

    if re.search(r"\b(no|without|don't need|do not need)\b[^.!?\n]{0,30}\b(login|log in|accounts?|sign[\s-]?up)\b", lowered):
        set_answer("auth", "No login needed")

    feature_map = [
        ("contact_form", "Contact form"), ("booking", "Booking / calendar"), ("blog", "Blog"),
        ("commerce", "E-commerce / checkout"), ("payments", "E-commerce / checkout"),
        ("search", "Search"), ("auth", "Login / accounts"),
    ]
    excluded = {
        item["noun"][:-1]
        if item["noun"].endswith("s") and not item["noun"].endswith("ss") and len(item["noun"]) > 3
        else item["noun"]
        for item in find_exclusions(text)
    }
    features = []
    for key, label in feature_map:
        words = FEATURE_BY_KEY[key][1]
        if any(noun in words or noun in label.lower() for noun in excluded):
            continue
        hit = _word_hits(lowered, words)
        if hit and not _negated(lowered, hit[0]) and not _uncertain(lowered, hit[0]) and label not in features:
            features.append(label)
    if category == "website" and "phone call" not in excluded and any(method["key"] == "phone" for method in find_contact_methods(text)):
        features.append("Phone enquiries")
    if features:
        set_answer("features", ", ".join(features))

    named = []
    for name in ("home", "about", "services", "portfolio", "pricing", "blog", "faq", "team", "gallery", "contact"):
        for match in re.finditer(rf"\b{name}\b(?P<tail>\s+(?:page|us))?", lowered):
            tail_after = lowered[match.end():match.end() + 6]
            if name == "contact" and tail_after.strip().startswith("form"):
                continue
            named.append(name.title())
            break
    if len(named) >= 2:
        set_answer("pageList", " + ".join(named))

    if re.search(r"\b(sell|selling|online sales|e-?commerce|webshop|online (?:shop|store)|checkout|order online|sell online)\b", lowered):
        set_answer("goal", "Online sales")
    elif re.search(r"\b(leads?|enquiries|inquiries|get clients|new customers)\b", lowered):
        set_answer("goal", "Lead generation")
    elif re.search(r"\b(portfolio|showcase)\b", lowered):
        set_answer("goal", "Information / portfolio")
    return found


# --------------------------------------------------------------------------- analysis
def _classify(sentence):
    """Yield (kind, text, rationale, priority, key) candidates for one sentence."""
    lowered = sentence.lower()
    out = []
    for key, words, kind, label, _ in FEATURES:
        hit = _word_hits(lowered, words)
        if hit and _uncertain(lowered, hit[0]):
            if key == "form" and any(o[4] == "contact_form" for o in out):
                continue
            out.append(("feature", f"{label[0].upper()}{label[1:]} is mentioned but not confirmed.", "The request raises it with uncertainty.", "medium", f"uncertain:{key}"))
            continue
        if hit and not _negated(lowered, hit[0]):
            if key == "form" and any(o[4] == "contact_form" for o in out):
                continue
            out.append((kind, f"{label[0].upper()}{label[1:]} is requested.", f"The request names {label}.", "high", key))
    for match in SURFACE_PATTERN.finditer(sentence):
        out.append(("deliverable", f"Project surface: {match.group(0)}.", "The request names a specific kind of build.", "high", f"surface:{match.group(0).lower()}"))
    for mention in find_platform_mentions(sentence):
        if mention["status"] == "confirmed":
            out.append(("constraint", f"Target platform named: {mention['platform']}.", "A platform is explicitly named for this phase.", "high", f"platform:{mention['key']}"))
        elif mention["status"] == "uncertain":
            out.append(("constraint", f"Target platform is unclear: {mention['platform']} is mentioned as later or optional.", "The platform is mentioned with uncertain timing or scope.", "high", f"platform-uncertain:{mention['key']}"))
        else:
            out.append(("scope", f"Platform explicitly excluded: {mention['platform']}.", "The request excludes this platform.", "medium", f"platform-excluded:{mention['key']}"))
    for method in find_contact_methods(sentence):
        out.append(("feature", f"Stated contact channel: {method['label']}.", "The request names a preferred contact channel.", "medium", f"contact:{method['key']}"))
    for match in PAGE_PATTERN.finditer(sentence):
        out.append(("deliverable", f"Page or screen count mentioned: {match.group(0)}.", "A page, screen or section count is explicitly stated.", "high", f"pages:{match.group(0).lower()}"))
    for match in QUANTITY_PATTERN.finditer(sentence):
        out.append(("deliverable", f"Scope includes {match.group(0)}.", "A countable scope detail is explicitly stated.", "medium", f"quantity:{match.group(0).lower()}"))
    for value in find_dates(sentence):
        out.append(("date", f"Timing mentioned: {value}.", "A date or time box is explicitly stated.", "high", f"date:{value.lower()}"))
    if CONTENT_OWNER_PATTERN.search(sentence):
        nouns = sorted({CONTENT_ALIASES.get(m.group(0).lower(), m.group(0).lower()) for m in CONTENT_NOUN_PATTERN.finditer(sentence)})
        out.append(("content", f"Client will provide: {', '.join(nouns)}.", "The request assigns content supply to the client.", "high", "content"))
    elif RESPONSIBILITY_PATTERN.search(sentence):
        kind_key = "content" if any(w in lowered for w in _CONTENT_WORDS) else "responsibility"
        out.append(("responsibility", sentence, "An owner or responsibility is explicitly stated.", "medium", kind_key))
    elif any(re.search(r"\b" + re.escape(w) + r"\b", lowered) for w in _DESIGN_WORDS):
        out.append(("design", sentence, "A design or brand detail is stated.", "medium", "design"))
    elif re.search(r"\b(must|need[s]?|required|should|has to|have to)\b", lowered) and not out:
        out.append(("constraint", sentence, "A requirement is explicitly stated.", "medium", "constraint"))
    return out


def deterministic_analyze(text, category, confidence=None):
    if confidence is None:
        _, confidence = detect_category(text)
    points, seen = [], set()
    english = is_english(text)
    page_conflict = bool(conflicting_page_counts(text))
    budget_conflict = bool(conflicting_budgets(text))

    def add(label, kind, point_text, quote, rationale, priority="medium", key=None):
        dedupe = (label, point_text.lower())
        if dedupe in seen:
            return
        seen.add(dedupe)
        point = {"id": f"p{len(points) + 1}", "label": label, "kind": kind, "text": point_text, "quote": quote, "rationale": rationale, "priority": priority}
        if key:
            point["key"] = key
        points.append(point)

    for sentence in split_sentences(text):
        detection = sentence if english else normalize(sentence)
        mentions = find_platform_mentions(detection)
        methods = find_contact_methods(detection)
        for kind, point_text, rationale, priority, key in _classify(detection):
            if page_conflict and key.startswith("pages:"):
                continue
            quote = sentence
            label = "confirmed"
            if key.startswith("uncertain:"):
                label = "unclear"
            elif key.startswith("platform-uncertain:"):
                label = "unclear"
                platform_key = key.split(":", 1)[1]
                quote = next((m["quote"] for m in mentions if m["key"] == platform_key), sentence) if english else sentence
            elif key.startswith("platform-excluded:"):
                platform_key = key.split(":", 1)[1]
                quote = next((m["quote"] for m in mentions if m["key"] == platform_key), sentence) if english else sentence
            elif key.startswith("contact:"):
                method_key = key.split(":", 1)[1]
                quote = next((m["quote"] for m in methods if m["key"] == method_key), sentence) if english else sentence
            add(label, kind, point_text, quote, rationale, priority, key)

    if budget_conflict:
        values = conflicting_budgets(text)
        last_quote = find_budgets(text)[-1]["quote"]
        add("unclear", "constraint", f"Two different budgets are stated ({', '.join(values)}). Confirm which applies.", last_quote,
            "The request contains conflicting budget figures.", "high", "budget:conflict")
    else:
        for budget in find_budgets(text):
            add("confirmed", "constraint", f"A budget of {budget['value']} is stated in the request.", budget["quote"], "The budget is written in the request.", "high", "budget")

    if page_conflict:
        add("unclear", "deliverable", f"Two different page or screen counts are stated ({', '.join(conflicting_page_counts(text))}). Confirm which applies.",
            text, "The request contains conflicting page or screen counts.", "high", "pages:conflict")

    exclusions = find_exclusions(text)
    for item in exclusions:
        add("confirmed", "scope", f"Explicitly excluded: {item['noun']}.", item["quote"], "The request says this is not wanted.", "medium", "exclusion")

    for item in find_vague(text):
        add("unclear", "scope", item["reason"], item["quote"], f"Vague term found: '{item['term']}'.", "high", f"vague:{item['section']}")

    # An explicit "no X" beats a passing mention of X: never claim a feature the client excluded.
    excluded_nouns = {
        item["noun"][:-1]
        if item["noun"].endswith("s") and not item["noun"].endswith("ss") and len(item["noun"]) > 3
        else item["noun"]
        for item in exclusions
    }

    def explicitly_excluded(point):
        key = point.get("key") or ""
        if key not in FEATURE_BY_KEY:
            return False
        words = FEATURE_BY_KEY[key][1]
        label = FEATURE_BY_KEY[key][3].lower()
        return any(noun in words or noun in label for noun in excluded_nouns)

    points = [point for point in points if not (point.get("label") == "confirmed" and explicitly_excluded(point))]
    for index, point in enumerate(points, 1):
        point["id"] = f"p{index}"

    suggested = suggested_answers(text, category)
    questions = all_questions(category)
    high_questions = [q for q in questions if q["priority"] == "high"]
    other_questions = [q for q in questions if q["priority"] != "high"]
    ordered = [q for q in high_questions if q["field"] == "budget"] + [q for q in high_questions if q["field"] != "budget"] + other_questions
    uncovered = [q for q in ordered if q["id"] not in suggested]
    for question in uncovered[:9]:
        add("missing", "decision", question["text"], None, f"Not settled in the request: {question['hint']}", question["priority"])

    client_questions = [
        {"id": q["id"], "text": q["text"], "reason": q["hint"], "priority": q["priority"]} for q in uncovered[:7]
    ]

    short_fields = {
        "budget": "the budget", "pageCount": "the page count", "deadline": "the deadline", "contentOwner": "who provides the content",
        "platform": "the platform", "auth": "the login approach", "features": "the required features", "goal": "the main goal",
        "pageList": "the page list", "designStyle": "the visual style", "definitionOfDone": "what done means",
    }

    def humanize(key):
        field = field_for_question(category, key)
        return short_fields.get(field) or "the " + re.sub(r"(?<!^)(?=[A-Z])", " ", field).lower()

    def article():
        return "an app" if category == "app" else "a service" if category == "service" else "a website"

    stated = [point["text"] for point in points if point["label"] == "confirmed"][:4]
    missing = sum(1 for point in points if point["label"] == "missing")
    if confidence == "low":
        parts = [f"The request does not clearly name the project type; this draft starts from {article()} and should be checked."]
    elif confidence == "medium":
        parts = [f"The request looks like {article()}."]
    else:
        parts = [f"You're after {article()}."]
    if stated:
        parts.append("Here is what you already said: " + " ".join(stated))
    if suggested:
        parts.append("That settles " + ", ".join(humanize(key) for key in suggested) + ".")
    conflicts = [point["text"] for point in points if (point.get("key") or "").endswith(":conflict")]
    if conflicts:
        parts.append("One detail needs confirming: " + conflicts[0])
    if missing:
        parts.append(f"There are {missing} decisions left before the brief is ready.")
    summary = " ".join(parts)
    return {
        "category": category,
        "summary": summary,
        "points": points,
        "questions": client_questions,
        "suggestedAnswers": suggested,
        "understanding": build_understanding(category, confidence, points, suggested, client_questions),
    }


def build_understanding(category, confidence, points, suggested, questions):
    clear = [point["text"] for point in points if point.get("label") == "confirmed"][:6]
    unclear = [
        {"text": point["text"], "quote": point.get("quote")}
        for point in points if point.get("label") == "unclear"
    ][:6]
    conflicts = [
        point["text"] for point in points
        if (point.get("key") or "").endswith(":conflict") or point.get("text", "").startswith("Conflict:")
    ][:4]
    return {
        "category": category,
        "categoryConfidence": confidence,
        "readback": clear,
        "needsClarification": unclear,
        "conflicts": conflicts,
        "notStated": [question["text"] for question in questions[:6]],
        "knownAnswers": sorted(suggested.keys()),
    }

# --------------------------------------------------------------------------- SRS
SECTION_PREFIX = {"2": "SC", "3": "ST", "4": "FR", "5": "NFR", "6": "IA", "7": "CR", "8": "DC", "9": "DA", "10": "CA", "11": "AC", "12": "TM", "13": "BG", "14": "OS", "15": "OQ"}

SRS_HEADINGS = [
    "1. Introduction", "2. Scope and Objectives", "3. Stakeholders and Responsibilities", "4. Functional Requirements",
    "5. Non-Functional Requirements", "6. Information Architecture and Screens", "7. Content Requirements", "8. Design Constraints",
    "9. Data, APIs and Integrations", "10. Constraints and Assumptions Log", "11. Acceptance Criteria and Definition of Done",
    "12. Timeline and Milestones", "13. Budget and Commercial Constraints", "14. Out of Scope", "15. Open Questions - To be Confirmed",
]

SECTION_INTRO = {
    "2": "Goals and boundaries of the engagement, limited to what was stated or answered.",
    "3": "Roles, owners and client duties, limited to explicit statements or answers.",
    "4": "Each requirement appears once, with its source and a check the client can run.",
    "5": "Quality targets. A target that is not measurable stays To be confirmed.",
    "6": "Pages, screens and journeys that were named or answered.",
    "7": "Who supplies content, in which languages, and the legal text required.",
    "8": "Style, brand and device constraints. Vague style words need a concrete reference.",
    "9": "Data, hosting and external services that shape the architecture.",
    "10": "Dependencies, conflicts between request and answers, and wording that must be pinned down.",
    "11": "Sign-off conditions. Each accepted requirement is traced to its check.",
    "12": "Only dates stated in the request or given as answers are recorded.",
    "13": "Only figures stated in the request or given as answers are recorded.",
    "14": "Exclusions stated by the client. Nothing is excluded implicitly.",
    "15": "Index of decisions to send to the client before estimating.",
}

FIELD_SECTION = {
    # website
    "goal": "2", "audience": "2", "pageCount": "6", "pageList": "6", "designStyle": "8", "brandAssets": "8", "contentOwner": "7",
    "cms": "4", "features": "4", "languages": "7", "devices": "8", "accessibility": "5", "seo": "5", "deadline": "12",
    "definitionOfDone": "11", "budget": "13", "approvalRounds": "11", "analyticsTools": "4", "hosting": "9", "legalPages": "7",
    "references": "8", "maintenance": "10",
    # app
    "platform": "2", "userRoles": "3", "coreJourneys": "6", "auth": "4", "dataEntities": "9", "offline": "5", "notifications": "4",
    "payments": "4", "integrations": "9", "adminPanel": "4", "backend": "9", "testing": "11", "onboarding": "4", "permissions": "4",
    "privacy": "5", "storeAccounts": "10", "support": "4",
    # service
    "serviceType": "2", "deliverables": "2", "clientResponsibilities": "3", "revisions": "11", "acceptance": "11", "pricing": "13",
    "access": "10", "confidentiality": "5", "communication": "3", "format": "2", "successMetrics": "11", "ownership": "13",
    "exclusions": "14", "contact": "3", "feedbackTurnaround": "3",
}

ANSWER_TEMPLATES = {
    "goal": "The primary goal of the website is: {value}.", "audience": "The target audience is: {value}.",
    "pageCount": "{P} shall comprise {value}.", "pageList": "{P} shall include these pages or sections: {value}.",
    "designStyle": "The visual style shall be: {value}.", "brandAssets": "Brand assets available for the design: {value}.",
    "contentOwner": "Content supply (text and images): {value}.", "cms": "Content editing capability: {value}.",
    "features": "{P} shall include these features: {value}.", "languages": "Language support: {value}.",
    "devices": "Device priority: {value}.", "accessibility": "{P} shall meet this accessibility target: {value}.",
    "seo": "SEO scope: {value}.", "deadline": "The delivery deadline is: {value}.", "definitionOfDone": "The work is done when: {value}.",
    "budget": "The stated budget is: {value}.", "approvalRounds": "Review rounds included in the plan: {value}.",
    "analyticsTools": "Analytics to be included: {value}.", "hosting": "Hosting and domain status: {value}.",
    "legalPages": "Legal pages required: {value}.", "references": "Reference sites for look and feel: {value}.",
    "maintenance": "Post-launch support: {value}.", "platform": "{P} shall run on: {value}.", "userRoles": "User roles: {value}.",
    "coreJourneys": "{P} shall support these core user journeys: {value}.", "auth": "Sign-in method: {value}.",
    "dataEntities": "{P} shall store this main data: {value}.", "offline": "Offline capability: {value}.",
    "notifications": "Notifications: {value}.", "payments": "Payments and billing: {value}.", "integrations": "External integrations: {value}.",
    "adminPanel": "Admin panel: {value}.", "backend": "Existing backend or database: {value}.", "testing": "Testing and release checks: {value}.",
    "onboarding": "User onboarding: {value}.", "permissions": "Permissions model: {value}.", "privacy": "Privacy and data-retention rules: {value}.",
    "storeAccounts": "App store developer accounts: {value}.", "support": "Help and support approach: {value}.",
    "serviceType": "The requested engagement is: {value}.", "deliverables": "The engagement shall produce: {value}.",
    "clientResponsibilities": "The client shall provide or do: {value}.", "revisions": "Revision rounds included: {value}.",
    "acceptance": "Deliverables are accepted by: {value}.", "pricing": "Pricing model: {value}.", "access": "Tools and access required: {value}.",
    "confidentiality": "Confidentiality and compliance: {value}.", "communication": "Progress reporting cadence: {value}.",
    "format": "Output format and length: {value}.", "successMetrics": "Success will be measured by: {value}.",
    "ownership": "Ownership of the finished work: {value}.", "exclusions": "Explicitly excluded: {value}.",
    "contact": "Day-to-day contact arrangement: {value}.", "feedbackTurnaround": "Client feedback turnaround: {value}.",
}

FIELD_CRITERIA = {
    "deadline": "Delivery happens on or before the stated date unless re-agreed in writing.",
    "budget": "Total cost does not exceed the stated figure without written approval.",
    "pageCount": "The delivered number of pages or screens equals the stated number.",
    "pageList": "Every listed page or section exists and is reachable.",
    "accessibility": "A documented accessibility check passes at the stated level.",
    "seo": "Each page has the agreed metadata; the checklist is reviewed with the client.",
    "contentOwner": "Content arrives by the agreed date and is approved by the client.",
    "platform": "The product installs and runs on each listed platform.",
    "revisions": "No more than the stated number of revision rounds is performed without a change order.",
    "approvalRounds": "No more than the stated number of review rounds is performed without a change order.",
    "definitionOfDone": "The client confirms each condition in writing.",
}
SECTION_CRITERIA = {
    "2": "Client confirms the scope statement in writing.", "3": "The named owner confirms the duty in writing.",
    "4": "Demonstrable in the delivered product.", "5": "Verified by a documented check against this target.",
    "6": "Delivered inventory matches the agreed list.", "7": "Content is received and approved by the agreed date.",
    "8": "Client approves the design against this constraint.", "9": "Integration or data handling is demonstrated end to end.",
    "10": "Owner confirms the item in writing.", "11": "Client signs off against this condition.",
    "12": "Milestone met or change agreed in writing.", "13": "Commercial terms confirmed in writing.",
    "14": "Client confirms the exclusion in writing.",
}
NEGATIVE_ANSWER = re.compile(r"^(no|none|neither)\b(?!\s+fixed)", re.I)
NEGATION_EXEMPT_FIELDS = {"deadline", "definitionOfDone", "exclusions", "pricing", "contact"}


def _jaccard(a, b):
    sa, sb = set(re.findall(r"[a-z]{3,}", a.lower())), set(re.findall(r"[a-z]{3,}", b.lower()))
    return len(sa & sb) / len(sa | sb) if sa and sb else 0.0


def _numbers(text):
    return {float(token.replace(",", "")) for token in re.findall(r"\d[\d,]*(?:\.\d+)?", text or "")}


def _point_route(point):
    """Return (section, field_hint) for a confirmed analysis point."""
    key = point.get("key") or ""
    kind = point.get("kind")
    text = point.get("text", "")
    lowered = text.lower()
    if key == "budget" or (kind == "constraint" and re.search(r"\bbudget\b", lowered)):
        return "13", "budget"
    if key == "date" or kind == "date" or key.startswith("date:"):
        return "12", "deadline"
    if key == "pages" or key.startswith("pages:") or (kind == "deliverable" and PAGE_PATTERN.search(text)):
        return "6", "pageCount"
    if key == "content":
        return "7", "contentOwner"
    if kind == "responsibility":
        return "3", None
    if key.startswith("platform-excluded:"):
        return "14", None
    if key.startswith("platform:"):
        return "2", "platform"
    if key.startswith("surface:") or key.startswith("quantity:"):
        return "2", None
    if key.startswith("contact:"):
        return "4", "features"
    if key == "exclusion" or kind == "scope":
        return "14", None
    if kind == "integration" or key in ("integration",) or re.search(r"\b(api|database|webhook)\b", lowered):
        return "9", None
    if kind == "design" or key == "design":
        return "8", None
    if kind == "content":
        return "7", None
    if key == "multilingual":
        return "7", None
    return "4", ("features" if key in FEATURE_BY_KEY else None)


def _point_statement(point, category):
    P = PRODUCT[category]
    key = point.get("key") or ""
    text = point.get("text", "").strip()
    if key in FEATURE_BY_KEY:
        return FEATURE_BY_KEY[key][4].format(P=P)
    if key == "budget":
        return text
    if key.startswith("platform:"):
        return f"{P} shall target the platform named in the request: {text.replace('Target platform named: ', '').rstrip('.')}."
    if key == "exclusion":
        return text.replace("Explicitly excluded:", "Out of scope:")
    if key.startswith("platform-excluded:"):
        return f"Out of scope: {_PLATFORM_LABEL.get(key.split(':', 1)[1], key.split(':', 1)[1])} is explicitly excluded."
    if key.startswith("contact:"):
        method = key.split(":", 1)[1]
        return f"{P} shall support {_CONTACT_LABEL.get(method, method)} as stated in the request."
    if key.startswith("surface:") or key.startswith("quantity:"):
        return text
    if key == "date" or point.get("kind") == "date" or key.startswith("date:"):
        return text
    if key == "pages" or key.startswith("pages:"):
        return text
    if key == "content" or point.get("kind") == "responsibility":
        return f"Responsibility stated in the request: {text}"
    if key == "design" or point.get("kind") == "design":
        return f"Design detail stated in the request: {text}"
    return f"{P} shall satisfy this stated need: {text}"


def _point_criteria(point, section):
    key = point.get("key") or ""
    quote = point.get("quote") or ""
    if key == "budget":
        crit = [FIELD_CRITERIA["budget"]]
    elif section == "12":
        crit = [FIELD_CRITERIA["deadline"]]
    elif section == "6":
        crit = [FIELD_CRITERIA["pageCount"]]
    elif section == "7":
        crit = [FIELD_CRITERIA["contentOwner"]]
    else:
        crit = [SECTION_CRITERIA.get(section, "Client confirms on review.")]
    if quote:
        crit.append(f"Matches the source wording: \u201c{quote}\u201d")
    return crit


def _vague_section(point):
    key = point.get("key") or ""
    if key.startswith("vague:"):
        return key.split(":", 1)[1]
    if key.startswith("uncertain:"):
        return "10"
    quote = _norm(point.get("quote"))
    for term, _, section in VAGUE_TERMS:
        if term not in _REGEX_TERMS and quote == term:
            return section
    return "10"


def open_questions(category, analysis, answers, request_answers, include_low=False):
    """Unresolved decisions from the question bank (id-based, so answered ones drop out)."""
    request_answers = request_answers or {}
    ordered = sorted(all_questions(category), key=lambda q: {"high": 0, "medium": 1, "low": 2}[q["priority"]])
    result = []
    for question in ordered:
        if question["priority"] == "low" and not include_low:
            continue
        value = answers.get(question["id"])
        if not is_undecided(value) or request_answers.get(question["id"]):
            continue
        result.append(question)
    return result


def compute_readiness(category, analysis, answers, request_answers):
    request_answers = request_answers or {}
    high = [q for q in all_questions(category) if q["priority"] == "high"]
    decided = [q for q in high if not is_undecided(answers.get(q["id"])) or request_answers.get(q["id"])]
    blockers = [q["text"] for q in high if q not in decided]
    vague = sum(1 for p in (analysis.get("points") or []) if p.get("label") == "unclear")
    score = round(100 * len(decided) / len(high)) if high else 100
    level = "ready" if score >= 85 else "nearly" if score >= 60 else "not_ready"
    return {"score": score, "decidedHigh": len(decided), "totalHigh": len(high), "blockers": blockers[:8], "vagueTerms": vague, "level": level}


TIMELINE_PHASES = {
    "website": [
        ("Discovery and scope", 0.12),
        ("UX and design", 0.20),
        ("Build and content", 0.38),
        ("Review and revisions", 0.18),
        ("Launch and handover", 0.12),
    ],
    "app": [
        ("Discovery and architecture", 0.10),
        ("UX and UI design", 0.18),
        ("Core build", 0.40),
        ("Integrations and QA", 0.20),
        ("Release", 0.12),
    ],
    "service": [
        ("Discovery and kickoff", 0.15),
        ("Research and analysis", 0.35),
        ("Draft and review", 0.30),
        ("Final delivery", 0.20),
    ],
}
DEFAULT_TIMELINE_WEEKS = {"website": 6.0, "app": 12.0, "service": 4.0}

_MONTHS = {
    "jan": 1, "january": 1, "feb": 2, "february": 2, "mar": 3, "march": 3, "apr": 4, "april": 4,
    "may": 5, "jun": 6, "june": 6, "jul": 7, "july": 7, "aug": 8, "august": 8, "sep": 9, "sept": 9,
    "september": 9, "oct": 10, "october": 10, "nov": 11, "november": 11, "dec": 12, "december": 12,
}


def _safe_date(year, month, day):
    today = date.today()
    try:
        value = date(int(year) if year else today.year, int(month), int(day))
    except (TypeError, ValueError):
        return None
    if not year and value < today:
        try:
            value = date(value.year + 1, value.month, value.day)
        except ValueError:
            return None
    return value


def _parse_date_value(value):
    text = normalize(value or "").lower()
    match = re.search(r"\b(\d{4})-(\d{1,2})-(\d{1,2})\b", text)
    if match:
        return _safe_date(match.group(1), match.group(2), match.group(3))
    match = re.search(r"\b(\d{1,2})/(\d{1,2})/(\d{2,4})\b", text)
    if match:
        year = int(match.group(3))
        return _safe_date(year + 2000 if year < 100 else year, match.group(2), match.group(1))
    match = re.search(r"\b(\d{1,2})(?:st|nd|rd|th)?\s+(?:of\s+)?([a-z]+)\b(?:\s*,?\s*(\d{4}))?", text)
    if match and match.group(2) in _MONTHS:
        return _safe_date(match.group(3), _MONTHS[match.group(2)], match.group(1))
    match = re.search(r"\b([a-z]+)\s+(\d{1,2})(?:st|nd|rd|th)?\b(?:\s*,?\s*(\d{4}))?", text)
    if match and match.group(1) in _MONTHS:
        return _safe_date(match.group(3), _MONTHS[match.group(1)], match.group(2))
    return None


def _duration_weeks(value):
    """Turn a deadline phrase or answer into a number of weeks, or None when open."""
    text = normalize(value or "").lower()
    if not text or re.search(r"no fixed date|not decided|not specified|not sure|tbd|unknown", text):
        return None
    match = re.search(r"(\d+(?:\.\d+)?)\s*-\s*(\d+(?:\.\d+)?)\s*(weeks?|months?)", text)
    if match:
        return float(match.group(2)) * (4.345 if match.group(3).startswith("month") else 1)
    match = re.search(r"under\s+(\d+(?:\.\d+)?)\s*(weeks?|months?)", text)
    if match:
        return float(match.group(1)) * (4.345 if match.group(2).startswith("month") else 1)
    match = re.search(r"(?:in|within|by)\s+(\d+(?:\.\d+)?)\s*(days?|weeks?|months?)", text)
    if match:
        unit = match.group(2)
        factor = 4.345 if unit.startswith("month") else (1 / 7 if unit.startswith("day") else 1)
        return max(float(match.group(1)) * factor, 1 / 7)
    match = re.search(r"(\d+(?:\.\d+)?)\s*(weeks?|months?)", text)
    if match:
        return float(match.group(1)) * (4.345 if match.group(2).startswith("month") else 1)
    parsed = _parse_date_value(text)
    if parsed:
        days = (parsed - date.today()).days
        if days > 0:
            return days / 7
    return None


def build_timeline(category, request_text, answers):
    """Indicative phase plan. Never presented as client-stated fact."""
    answers = answers or {}
    deadline_value = ""
    for key, value in answers.items():
        question = question_for(category, key)
        if question and question["field"] == "deadline" and not is_undecided(value):
            deadline_value = value.strip()
            break

    weeks = _duration_weeks(deadline_value) if deadline_value else None
    label = deadline_value
    if weeks is None:
        for candidate in find_dates(request_text):
            weeks = _duration_weeks(candidate)
            if weeks is not None:
                label = label or candidate
                break

    basis = "deadline" if weeks is not None else "indicative"
    total = round(max(1.0, min(52.0, float(weeks if weeks is not None else DEFAULT_TIMELINE_WEEKS.get(category, 6.0)))), 1)

    phases, cursor = [], 0.0
    templates = TIMELINE_PHASES.get(category, TIMELINE_PHASES["website"])
    for index, (name, weight) in enumerate(templates, 1):
        start = round(total * cursor, 1)
        cursor += weight
        end = total if index == len(templates) else round(total * cursor, 1)
        phases.append({"id": f"TM-P{index:02d}", "name": name, "start": start, "weeks": round(max(end - start, 0.1), 1)})

    if basis == "deadline":
        assumptions = [
            f"Back-planned from the stated deadline ({label}). Phase lengths are indicative and assume an immediate start.",
            "Durations assume content, feedback and decisions arrive on time; waiting time is not included.",
            "Confirm the start date and review rounds before treating these dates as commitments.",
        ]
    else:
        assumptions = [
            f"No deadline was confirmed, so this is an indicative {total:g}-week plan.",
            "Durations assume content, feedback and decisions arrive on time; waiting time is not included.",
            "Confirm the start date and review rounds before treating these dates as commitments.",
        ]

    return {
        "unit": "week",
        "total": total,
        "basis": basis,
        "deadlineLabel": label or None,
        "phases": phases,
        "assumptions": assumptions,
    }


def deterministic_srs(request_text, category, analysis, answers, request_answers=None):
    request_answers = request_answers or {}
    answers = {k: (v or "").strip() for k, v in (answers or {}).items() if isinstance(v, str)}
    P = PRODUCT.get(category, "The solution")
    points = analysis.get("points", []) or []
    confirmed = [p for p in points if p.get("label") == "confirmed"]
    reqs = {section: [] for section in SECTION_PREFIX}  # section -> list of dict
    seen_text = set()

    def push(section, text, source, priority, criteria, evidence=None):
        key = (section, _norm(text))
        if key in seen_text:
            return None
        seen_text.add(key)
        item = {"section": section, "text": text, "source": source, "priority": priority or "medium", "criteria": criteria, "evidence": evidence}
        reqs[section].append(item)
        return item

    # 1. confirmed points -> exactly one section each
    covered_fields = set()
    for point in confirmed:
        section, field = _point_route(point)
        if field:
            covered_fields.add(field)
        statement = _point_statement(point, category)
        push(section, statement, "Original request", point.get("priority", "medium"), _point_criteria(point, section), point.get("quote"))

    # 2. explicit answers -> routed by field, de-duplicated against request points
    for key, value in answers.items():
        question = question_for(category, key)
        if not question or is_undecided(value):
            continue
        field = question["field"]
        from_request = _norm(request_answers.get(question["id"], "")) == _norm(value) and bool(request_answers.get(question["id"]))
        if from_request and field in covered_fields:
            continue
        section = FIELD_SECTION.get(field, "10")
        source = "Original request" if from_request else "Client answer"
        evidence = "Detected in the request" if from_request else f"Answer to: {question['text']}"
        if NEGATIVE_ANSWER.match(value) and field not in NEGATION_EXEMPT_FIELDS:
            push("14", f"Out of scope per client: {question['text'].rstrip('?')} - {value}.", source, question["priority"], [SECTION_CRITERIA["14"]], evidence)
            continue
        if field == "exclusions" and _norm(value) in ("nothing specific",):
            continue
        if field == "deadline" and _norm(value) == "no fixed date":
            push("12", "No fixed deadline has been set.", source, question["priority"], ["A date is agreed before the schedule is committed."], evidence)
            continue
        template = ANSWER_TEMPLATES.get(field, "{q}: {value}.")
        text = template.format(P=P, value=value.rstrip("."), q=question["text"].rstrip("?"))
        criteria = [FIELD_CRITERIA.get(field, SECTION_CRITERIA.get(section, "Client confirms on review."))]
        item = push(section, text, source, question["priority"], criteria, evidence)
        # conflict between the request and a later answer
        if item and not from_request and field in ("budget", "pageCount") and field in covered_fields:
            stated = [p for p in confirmed if _point_route(p)[1] == field]
            request_numbers = set().union(*[_numbers(p.get("quote") or p.get("text")) for p in stated]) if stated else set()
            answer_numbers = _numbers(value)
            if request_numbers and answer_numbers and not request_numbers & answer_numbers:
                push("10", f"Conflict: the request states {', '.join(sorted(str(int(n)) if n == int(n) else str(n) for n in request_numbers))} but the answer says '{value}'. Confirm which applies.",
                     "To be confirmed", "high", ["Client confirms the correct figure in writing."], f"Request vs answer for {field}")

    # 3. unresolved decisions from the question bank, routed to their section
    for question in open_questions(category, analysis, answers, request_answers):
        section = FIELD_SECTION.get(question["field"], "10")
        push(section, f"To be confirmed: {question['text']}", "To be confirmed", question["priority"], ["Answer required before this can be estimated."], question["hint"])

    # 4. vague wording and custom AI-found gaps
    bank_texts = [q["text"] for q in all_questions(category)]
    resolved_by_section = {"8": "designStyle", "12": "deadline"}  # an answer here settles the vague wording
    answered_fields = {q["field"] for k, v in answers.items() if (q := question_for(category, k)) and not is_undecided(v)} | covered_fields
    for point in points:
        if point.get("label") == "unclear":
            section = _vague_section(point)
            if resolved_by_section.get(section) in answered_fields:
                continue
            push(section, f"To be confirmed: {point['text']}", "To be confirmed", point.get("priority", "high"),
                 ["Answer required before this can be estimated."], point.get("quote"))
        elif point.get("label") == "missing" and not any(_jaccard(point.get("text", ""), t) >= 0.5 for t in bank_texts):
            push("10", f"To be confirmed: {point['text']}", "To be confirmed", point.get("priority", "medium"), ["Answer required before this can be estimated."], None)

    # 5. open-question index
    open_items = open_questions(category, analysis, answers, request_answers)
    for question in open_items[:10]:
        push("15", question["text"], "To be confirmed", question["priority"], ["Answer required before this can be estimated."], question["hint"])

    # numbering: one global sequence per prefix
    counters = {}
    sections = []
    id_by_text = {}
    for number in range(1, 16):
        sid = str(number)
        prefix = SECTION_PREFIX.get(sid)
        items = []
        for entry in reqs.get(sid, []):
            counters[prefix] = counters.get(prefix, 0) + 1
            item = {"id": f"{prefix}-{counters[prefix]:03d}", "text": entry["text"], "source": entry["source"], "priority": entry["priority"], "criteria": entry["criteria"], "evidence": entry["evidence"]}
            items.append(item)
            id_by_text[(sid, _norm(entry["text"]))] = item["id"]
        sections.append({"id": sid, "heading": SRS_HEADINGS[number - 1], "paragraphs": [], "items": items})

    # acceptance criteria traced to real functional requirement IDs
    ac_items = sections[10]["items"]
    for item in sections[3]["items"]:
        if item["source"] != "To be confirmed":
            counters["AC"] = counters.get("AC", 0) + 1
            ac_items.append({"id": f"AC-{counters['AC']:03d}", "text": f"{item['id']} is accepted when: {item['criteria'][0]}", "source": item["source"],
                             "priority": item["priority"], "criteria": [f"Traces to {item['id']}."], "evidence": item["evidence"]})

    def count(section):
        items = sections[int(section) - 1]["items"]
        return len([i for i in items if i["source"] != "To be confirmed"]), len([i for i in items if i["source"] == "To be confirmed"])

    for section in sections:
        sid = section["id"]
        if sid == "1":
            section["paragraphs"] = [
                f"Purpose: this document turns one {category} request into a requirements specification that a client can approve and a team can estimate.",
                f"Source request (verbatim): {request_text}",
                "Source labels: Your request = written in the original message; Your answer = given in the question step; To be confirmed = not yet decided and never treated as fact.",
            ]
            continue
        confirmed_count, tbc_count = count(sid)
        intro = SECTION_INTRO.get(sid, "")
        if not (confirmed_count or tbc_count):
            section["paragraphs"] = [intro, "Nothing has been stated or answered for this section yet."] if sid != "14" else [intro, "No exclusion has been stated. Confirm what is out of scope before work starts."]
        else:
            counts = []
            if confirmed_count:
                counts.append(f"{confirmed_count} sourced item" + ("" if confirmed_count == 1 else "s"))
            if tbc_count:
                counts.append(f"{tbc_count} to be confirmed")
            section["paragraphs"] = [intro, ", ".join(counts) + "."]
        if sid == "2" and analysis.get("summary"):
            section["paragraphs"].insert(1, analysis["summary"])

    readiness = compute_readiness(category, analysis, answers, request_answers)
    checklist = []
    for section in sections:
        if section["id"] in ("2", "4", "6", "7", "9"):
            for item in section["items"]:
                if item["source"] != "To be confirmed" and len(checklist) < 15:
                    checklist.append({**item, "id": f"d{len(checklist) + 1:03d}", "done": False})

    today = date.today().isoformat()
    label = category.title()
    return {
        "title": f"{label} Requirements Specification",
        "subtitle": "Generated from a single request. Confirmed facts are sourced; everything else is To be confirmed.",
        "summary": analysis.get("summary", ""),
        "sections": sections,
        "checklist": checklist,
        "clientQuestions": [q["text"] for q in open_items[:7]],
        "assumptions": [],
        "timeline": build_timeline(category, request_text, answers),
        "meta": {"version": "0.1", "status": "Draft for client review", "date": today, "category": category,
                 "revisions": [{"version": "0.1", "date": today, "note": "Generated by BriefReady from the original request and client answers."}]},
        "readiness": readiness,
    }
