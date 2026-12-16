"""Risk Mitigation, Monitoring and Management (RMMM) register for BriefReady.

Risks are derived deterministically from the brief, confirmed answers and the
cost estimate. Scores are heuristic (probability x impact, 1-5) and every risk
carries a mitigation, a monitoring metric with cadence and threshold, and a
contingency response. The register is a living document for the delivery team.
"""
import re

import rules
from estimation import _inr_text, build_estimate, derive_signals

LEVELS = (
    (15, "critical"),
    (10, "high"),
    (5, "medium"),
    (0, "low"),
)


def risk_level(score):
    for threshold, label in LEVELS:
        if score >= threshold:
            return label
    return "low"


def _clamp(value):
    try:
        return max(1, min(5, int(value)))
    except (TypeError, ValueError):
        return 3


def build_risk_management(request_text, category, analysis, answers, request_answers=None, estimate=None):
    category = category if category in ("website", "app", "service") else "website"
    analysis = analysis if isinstance(analysis, dict) else {}
    answers = answers if isinstance(answers, dict) else {}
    request_answers = request_answers if isinstance(request_answers, dict) else {}
    if estimate is None:
        estimate = build_estimate(request_text, category, analysis, answers, request_answers)
    signals = derive_signals(category, request_text, analysis, answers, request_answers)
    readiness = rules.compute_readiness(category, analysis, answers, request_answers)
    request_lower = (request_text or "").lower()
    candidates = []

    def add(group, title, description, probability, impact, trigger, mitigation, metric, cadence, threshold, contingency, owner, basis=None):
        p, i = _clamp(probability), _clamp(impact)
        candidates.append({
            "category": group,
            "title": title,
            "description": description,
            "probability": p,
            "impact": i,
            "score": p * i,
            "level": risk_level(p * i),
            "trigger": trigger,
            "mitigation": mitigation,
            "monitoring": {"metric": metric, "cadence": cadence, "threshold": threshold},
            "contingency": contingency,
            "owner": owner,
            "status": "Open",
            "basis": basis or [],
        })

    # --- Baseline and requirement risks -------------------------------------
    add(
        "Commercial", "Estimation uncertainty",
        "The function-point estimate is based on the current brief, assumptions and confirmed answers; unconfirmed scope can move effort and cost.",
        3, 4,
        "Any new or changed requirement after sign-off, or a decision that contradicts the brief.",
        "Review the estimate with the delivery team after discovery, re-baseline at milestones, and keep every scope item traceable to a confirmed requirement.",
        "Effort spent vs estimate and change requests logged", "Weekly", "More than 10% variance or any unapproved scope change",
        "Hold contingency and re-estimate before extra work starts; agree a change request in writing.",
        "Project lead", [estimate.get("formula", "Function Point estimate")],
    )

    if signals["vague_count"]:
        vague_word = "statement was" if signals["vague_count"] == 1 else "statements were"
        add(
            "Requirements", "Unclear or unquantified requirements",
            f"{signals['vague_count']} vague or unquantified {vague_word} found in the request; vague wording can expand scope if treated as agreed.",
            4, 4,
            "A vague requirement is accepted without a measurable definition or acceptance test.",
            "Replace vague wording with measurable acceptance criteria before build, and confirm open items with the client in writing.",
            "High-priority To be confirmed items still open", "At kickoff, then weekly", "Any high-priority open item not answered after kickoff",
            "Pause dependent work and re-estimate the scope with the client.",
            "Business analyst / project lead", ["Vague terms detected in the request"],
        )

    points = analysis.get("points", []) if isinstance(analysis, dict) else []
    has_conflict = bool(rules.conflicting_budgets(request_text)) or bool(rules.conflicting_page_counts(request_text)) or any(
        point.get("label") == "unclear" and re.search(r"conflict|two different", f"{point.get('key', '')} {point.get('text', '')} {point.get('quote', '')}", re.I)
        for point in points
    )
    if has_conflict:
        add(
            "Requirements", "Conflicting stated figures",
            "Two or more different figures or requirements conflict in the brief; the wrong figure would invalidate the estimate and acceptance criteria.",
            4, 4,
            "The team plans against one figure while the client expects the other.",
            "Ask the client to confirm the correct figure in writing and update the brief, estimate and acceptance criteria together.",
            "Unresolved conflicts in the brief", "Before estimate sign-off", "Any conflict still open when work starts",
            "Treat the conflicting item as out of scope until a written decision is received and re-plan.",
            "Project lead", ["Conflicting facts detected in request or answers"],
        )

    blockers = readiness.get("blockers") or []
    if blockers:
        question_word = "question is" if len(blockers) == 1 else "questions are"
        add(
            "Requirements", "Incomplete requirement decisions",
            f"{len(blockers)} high-priority {question_word} unanswered (for example: {blockers[0]}).",
            4 if len(blockers) >= 3 else 3, 4,
            "Build or estimation starts while essential decisions are still open.",
            "Run a short discovery or questionnaire to close blocking questions and record answers in the brief before committing dates.",
            "High-priority questions unanswered", "Before kickoff, then weekly", "Any blocking question still open at kickoff",
            "Keep unresolved items out of the committed scope, or re-plan cost and dates once answers arrive.",
            "Client / project lead", blockers[:3],
        )

    done = signals["fields"].get("definitionOfDone", "") or signals["fields"].get("acceptance", "")
    if not done or rules.is_undecided(done) or "not sure" in str(done).lower():
        add(
            "Quality", "No measurable definition of done",
            "Acceptance criteria or a definition of done were not confirmed, so completion may be disputed.",
            3, 3,
            "The client and team disagree about whether a deliverable is complete.",
            "Agree a written checklist of acceptance criteria and testable conditions before build starts.",
            "Definition of done agreed and signed off", "Before build starts", "Not agreed by the first milestone",
            "Hold final acceptance until a written checklist is agreed; document any disputed item as a change.",
            "Project lead", [],
        )

    if category == "website":
        content = signals["content_owner"]
        if not content or "not sure" in content.lower() or "client provides" in content.lower() or "to be sourced" in content.lower():
            unresolved = not content or "not sure" in content.lower()
            add(
                "Requirements", "Content supply may delay delivery",
                "Website text, images or branding are not fully assigned or may depend on client-supplied material.",
                4 if unresolved else 3, 3,
                "Content needed for a page is missing or arrives late.",
                "Agree a content checklist with owners and due dates before design is finalized; provide placeholders where appropriate.",
                "Content items received vs due", "Weekly", "Any overdue item that blocks a milestone",
                "Re-sequence dependent pages or use agreed placeholders and move the launch date.",
                "Content lead / project lead", [f"Content owner: {content}" if content else "Content ownership not confirmed"],
            )

    if re.search(r"\betc\b|and more|whatever|flexible|something like", request_lower):
        add(
            "Scope", "Open-ended scope may cause creep",
            "The request uses open-ended wording that leaves the feature list undefined.",
            4, 3,
            "Additional features are assumed to be included without a change request.",
            "Convert open-ended phrasing into an explicit in-scope list with exclusions before estimate sign-off.",
            "Unlisted items requested after sign-off", "Every scope review", "More than 1 unplanned item raised in a week",
            "Log as a change request, estimate the impact, and agree cost/date adjustment before work.",
            "Project lead", ["Open-ended wording detected"],
        )

    # --- Commercial and schedule risks --------------------------------------
    budget_status = estimate.get("budget", {}).get("status")
    if budget_status in ("not_stated", "unparsed"):
        add(
            "Commercial", "Budget range is not confirmed",
            "No usable budget range was stated, so affordability and scope trade-offs cannot be checked.",
            4, 4,
            "Proposal or build proceeds without an agreed budget ceiling.",
            "Confirm a budget range and decision-maker before detailed design; present options at different scope levels.",
            "Budget range confirmed", "Before proposal sign-off", "Not confirmed by kickoff",
            "Limit work to paid discovery until a budget is agreed; present a reduced-scope option.",
            "Project lead / client", [],
        )
    elif budget_status == "above":
        budget = estimate["budget"]
        ceiling = budget.get("range", {}).get("ceiling")
        add(
            "Commercial", "Estimate exceeds the stated budget",
            f"The likely estimate is {_inr_text(estimate['cost']['likely'])} against a stated ceiling of {_inr_text(ceiling or 0)}.",
            4, 5,
            "The client keeps the budget fixed while the scope stays as written.",
            "Reconcile scope with the budget: prioritise must-haves, phase delivery, or agree a higher budget before build.",
            "Estimate range vs budget ceiling", "At proposal, then each milestone", "Likely cost above the stated ceiling",
            "Offer a reduced-scope option or staged payments; do not commit work above the approved budget.",
            "Client / project lead", [budget.get("message", "")],
        )

    schedule = estimate.get("schedule", {})
    if schedule.get("basis") != "deadline":
        add(
            "Schedule", "Deadline is not confirmed",
            "No confirmed deadline or launch date was provided, so the plan relies on an indicative default duration.",
            4, 3,
            "Work starts without agreed target dates or milestones.",
            "Agree a target launch date, start date and review milestones before committing capacity.",
            "Target date and milestones signed off", "Before kickoff", "No date agreed at kickoff",
            "Plan by milestones and confirm dates before committing; treat dates as indicative until signed off.",
            "Project lead / client", [schedule.get("message", "")],
        )

    if schedule.get("status") in ("exceeds", "tight") and schedule.get("basis") == "deadline":
        exceeds = schedule["status"] == "exceeds"
        add(
            "Schedule", "Estimated effort exceeds the deadline" if exceeds else "Limited schedule buffer against the deadline",
            schedule.get("message", "Estimated duration is close to or beyond the planned timeline."),
            4 if exceeds else 3, 5 if exceeds else 4,
            "Estimated remaining effort exceeds the weeks available before the deadline.",
            "Reduce scope, add capacity, or renegotiate the deadline with the client before build starts; track burn-up weekly.",
            "Estimated remaining effort vs weeks left", "Weekly", "Projected completion later than the target date",
            "Renegotiate the deadline, add capacity, or cut lower-priority scope with written client approval.",
            "Project lead", [schedule.get("message", "")],
        )

    team_size = estimate.get("duration", {}).get("teamSize", 1)
    if team_size <= 1.2:
        add(
            "Delivery", "Single-person delivery dependency",
            "The estimate assumes one person delivering the work, so absence or overload directly delays the project.",
            3, 4,
            "The primary delivery person is unavailable or overloaded.",
            "Document decisions and code, keep a backup reviewer available, and avoid single-person knowledge silos.",
            "Delivery capacity vs plan and key-person availability", "Weekly", "Any unplanned absence or more than 10% schedule slip",
            "Reduce scope or extend the timeline; bring in backup capacity for critical work.",
            "Project lead", [f"Team size assumed: {team_size:g}"],
        )
    # --- Technical, quality and compliance risks ---------------------------
    if signals["payments"]:
        add(
            "Technical", "Payment integration or transaction failure",
            "Payments add a third-party integration, reconciliation and failure-handling scope.",
            3, 5,
            "A payment fails, a webhook is missed, or test and live provider behaviour differ.",
            "Use the provider sandbox first, test success/failure/refund paths, verify webhooks with retries, and plan reconciliation.",
            "Payment success rate and failed transactions", "During testing, then daily at launch", "Success rate below 98% or unexplained failed transactions",
            "Pause launch, switch to manual invoicing, or roll back the provider configuration until resolved.",
            "Tech lead", ["Payments or commerce requested"],
        )

    if signals["auth"] or signals["roles"] >= 2 or signals["admin"]:
        add(
            "Technical", "Access control or security weakness",
            "Accounts, roles or admin access create security and permission risks.",
            3, 5,
            "A permission gap, weak authentication, or unauthorised access is found.",
            "Apply least-privilege roles, secure authentication and session handling, server-side checks, and a security review before launch.",
            "Failed logins, permission defects and security findings", "Each milestone and before launch", "Any high-severity finding or unauthorised access path",
            "Freeze release and patch the issue before launch; review affected accounts and data.",
            "Tech lead", ["Authentication, roles or admin scope detected"],
        )

    external_items = list(signals["integration_items"])
    if signals["maps"] and not any("map" in item for item in external_items):
        external_items.append("maps service")
    if external_items:
        add(
            "Technical", "Third-party integration dependency",
            "The project depends on external services: " + ", ".join(external_items[:4]) + ".",
            4 if len(external_items) > 1 else 3, 3,
            "A third-party API is unavailable, changes, or has unexpected limits.",
            "Confirm API docs, credentials, sandboxes, rate limits and support terms early; test integration contracts before milestones.",
            "Integration test failures and vendor API status", "During build and before each milestone", "API unavailable for more than one day or a breaking API change",
            "Feature-flag the integration, use a manual fallback, or adjust scope with the client.",
            "Tech lead", [f"External services: {', '.join(external_items[:4])}"],
        )

    if signals["privacy"]:
        add(
            "Compliance", "Privacy or compliance requirements",
            "Personal data, privacy rules or confidentiality obligations must be handled correctly.",
            3, 4,
            "Data collection, retention or consent does not meet the required rules.",
            "Map data flows, agree retention and consent rules, use appropriate agreements, and obtain legal/compliance review before launch.",
            "Open privacy and compliance actions", "Before build starts and before launch", "Any unresolved compliance action near launch",
            "Delay the affected feature until approved, or remove the data collection that causes the risk.",
            "Project lead / legal", ["Privacy, compliance or confidentiality signal detected"],
        )

    if signals["offline"]:
        add(
            "Technical", "Offline sync complexity",
            "Offline access with synchronisation adds conflict resolution, local storage and retry logic.",
            3, 4,
            "Conflicting edits or failed syncs cause data loss or duplicated records.",
            "Prototype the sync model early, define conflict resolution rules, and test poor or interrupted connectivity.",
            "Sync conflict defects and failed sync attempts", "Each build during development", "Any data-loss or unresolved conflict defect",
            "Ship online-only first and phase offline sync into a later release.",
            "Tech lead", ["Offline access requested"],
        )

    if category == "app" and signals["backend"] and ("existing" in signals["backend"] or "legacy" in signals["backend"]):
        add(
            "Technical", "Legacy or existing backend integration",
            "The app must connect to an existing API or database with unknown constraints.",
            3, 4,
            "The existing system's schema or API differs from what was assumed.",
            "Run API/data discovery, write contract tests, and keep an adapter or rollback layer between systems.",
            "Contract test pass rate and data-mapping defects", "Weekly during integration", "Any breaking mismatch with the existing system",
            "Add an adapter layer, phase the integration, or re-scope the affected feature.",
            "Tech lead", [f"Existing backend: {signals['backend']}"],
        )

    if signals["multilingual"]:
        add(
            "Technical", "Translation and multilingual QA",
            "Multiple languages add translation dependency, layout checks and locale testing.",
            3, 3,
            "Translations arrive late, are inconsistent, or break layouts.",
            "Freeze source copy, assign a translation owner, and include locale review in QA.",
            "Translated strings approved vs planned", "Weekly", "Any locale missing strings at QA",
            "Launch the primary language first or move the launch date.",
            "Content lead / project lead", ["Multiple languages requested"],
        )

    store = signals["store_accounts"]
    platform = signals["platform"]
    if category == "app" and (store == "none yet" or (store == "one ready" and ("ios" in platform or "android" in platform))):
        add(
            "Delivery", "App store release dependency",
            "App store developer accounts or signing assets are missing or incomplete.",
            4 if store == "none yet" else 3, 3,
            "Release is blocked waiting for store accounts, certificates or review.",
            "Verify store accounts, credentials, certificates and review requirements early in delivery.",
            "Store accounts and signing assets ready", "Before build starts", "Any missing account at the release checklist",
            "Shift the release date or ship the web/PWA version first.",
            "Client / release manager", [f"Store accounts: {store}"],
        )

    if category == "website":
        hosting = signals["hosting"]
        if hosting != "both are ready":
            add(
                "Delivery", "Hosting and domain readiness",
                "Hosting or domain access is not confirmed, which can block launch and DNS cutover.",
                3, 2,
                "Launch is blocked because credentials, DNS or hosting are unavailable.",
                "Confirm ownership, credentials and DNS access before build; deploy to staging first.",
                "Hosting and domain access ready", "Before launch", "No access one week before launch",
                "Deploy on staging and delay DNS cutover until access is resolved.",
                "Client / tech lead", [f"Hosting status: {hosting or 'not confirmed'}"],
            )

    if category == "app":
        testing = signals["testing"]
        if not testing or "manual qa on main flows" in testing or "not sure" in testing:
            add(
                "Quality", "Quality assurance coverage",
                "Testing expectations are undefined or limited to manual checks on main flows.",
                3, 3,
                "A defect reaches release because critical paths were not tested.",
                "Define a test plan for critical flows, automate high-risk checks where practical, and review results before release.",
                "Critical-path test pass rate", "Before each milestone", "Any failed critical test at release",
                "Block release until the defect is fixed or the client accepts it in writing.",
                "QA / tech lead", [f"Testing answer: {testing or 'not confirmed'}"],
            )

    if category == "service":
        if not signals["feedback"] or "milestones" in signals["feedback"] or "not sure" in signals["feedback"] or not signals["contact_person"] or "whoever" in signals["contact_person"]:
            add(
                "Delivery", "Slow feedback or unclear decision-maker",
                "The day-to-day contact or feedback turnaround is unclear, which can stall reviews and approvals.",
                3, 4,
                "Approvals arrive late or from multiple stakeholders with conflicting feedback.",
                "Name one decision-maker, agree a feedback SLA, and route approvals through that person.",
                "Feedback turnaround vs agreed SLA", "Weekly", "Any approval more than 3 business days late",
                "Escalate to the project sponsor, pause the clock, and re-plan dates; proceed only on written approval.",
                "Client sponsor / project lead", [],
            )
        if not signals["ownership"] or "shared" in signals["ownership"]:
            add(
                "Commercial", "Ownership and reuse rights unclear",
                "Intellectual property ownership or reuse rights for the deliverables are not settled.",
                3, 3,
                "A dispute arises over reuse, licensing or ownership at handover.",
                "Agree ownership, licence and reuse terms in writing before work begins.",
                "IP/licence terms signed off", "Before work starts", "Not signed off by first deliverable",
                "Withhold final handover until terms are agreed; use a standard licence in the meantime.",
                "Project lead", [],
            )
        if not signals["access"] or "new accounts" in signals["access"]:
            add(
                "Delivery", "Access and account setup dependency",
                "Client systems, accounts or data access are not ready, which can delay the start.",
                3, 2,
                "Work cannot begin because access is missing or delayed.",
                "List required access and accounts before kickoff, with owners and dates.",
                "Required access items provided", "Before kickoff", "Any required access item missing at kickoff",
                "Start with available materials and re-plan dependent tasks once access arrives.",
                "Client / project lead", [],
            )

    if category == "website":
        approvals = signals["approvals"]
        if not approvals or "not sure" in approvals:
            add(
                "Schedule", "Review rounds not agreed",
                "The number of review rounds is undefined, so feedback can become an endless loop.",
                3, 3,
                "Stakeholders request repeated changes beyond the planned review rounds.",
                "Agree the number of review rounds and one consolidated feedback owner before design starts.",
                "Review rounds used vs agreed", "After each review", "More than the agreed number of rounds",
                "Treat extra rounds as a change request with a cost and date impact.",
                "Project lead", [f"Approval rounds: {approvals or 'not confirmed'}"],
            )
    ordered = sorted(enumerate(candidates), key=lambda item: (-item[1]["score"], item[0]))
    selected = [risk for _, risk in ordered[:15]]
    for index, risk in enumerate(selected, 1):
        risk["id"] = f"R-{index:03d}"

    counts = {label: sum(1 for risk in selected if risk["level"] == label) for label in ("critical", "high", "medium", "low")}
    overall_score = max((risk["score"] for risk in selected), default=0)
    overall_level = risk_level(overall_score)
    top_title = selected[0]["title"] if selected else "None"
    risk_word = "risk" if len(selected) == 1 else "risks"
    summary = (
        f"{len(selected)} {risk_word} identified: {counts['critical']} critical, {counts['high']} high, "
        f"{counts['medium']} medium, {counts['low']} low. Top risk: {top_title} (score {overall_score})."
    )

    return {
        "method": "Risk Mitigation, Monitoring and Management (SEI-style RMMM)",
        "summary": summary,
        "overallScore": overall_score,
        "overallLevel": overall_level,
        "counts": counts,
        "identified": len(candidates),
        "total": len(selected),
        "register": selected,
        "strategy": {
            "mitigation": "Reduce likelihood or impact before a risk occurs: close open decisions, agree content and access early, and prefer proven integrations with fallbacks.",
            "monitoring": "Track each metric on the cadence shown in the register; review the register weekly and at every milestone.",
            "management": "When a threshold is breached, execute the contingency plan, re-estimate the impact on cost and schedule, and record the decision with the client.",
        },
        "reviewCadence": "Review weekly and at every milestone; re-score after any scope, budget or deadline change.",
        "assumptions": [
            "Likelihood and impact are heuristic 1-5 ratings derived from the brief; the delivery team should review and adjust them.",
            "Scores are probability × impact. Levels: low 1-4, medium 5-9, high 10-14, critical 15-25.",
            "This register is a living document: add new risks and update status as discovery uncovers more information.",
        ],
    }
