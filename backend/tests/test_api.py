import app as flask_app


def client():
    return flask_app.app.test_client()


def test_health_offline():
    assert client().get("/api/health").json["mode"] == "offline"


def test_validation_and_unknown_api_route():
    c = client()
    assert c.post("/api/analyze", json={"request": "x"}).status_code == 400
    assert c.get("/api/nope").status_code == 404 and c.get("/api/nope").is_json


def test_full_flow_ignores_unknown_answer_ids():
    c = client()
    text = "Build a website with a contact form. Budget 3000."
    analysis = c.post("/api/analyze", json={"request": text}).json
    payload = {"request": text, "category": analysis["category"], "analysis": analysis,
               "answers": {**analysis["suggestedAnswers"], "evil": "x", "w-goal": "Lead generation"}, "requestAnswers": analysis["suggestedAnswers"]}
    srs = c.post("/api/srs", json=payload).json
    flat = " ".join(i["text"] for s in srs["sections"] for i in s["items"])
    assert "Lead generation" in flat and "evil" not in flat
    assert srs["meta"]["version"] == "0.1" and "score" in srs["readiness"]


def test_payload_size_limit():
    big = {"request": "a" * 600_000}
    assert client().post("/api/analyze", json=big).status_code == 413


def test_docx_export_round_trips():
    import io
    from docx import Document
    c = client()
    text = "Build a website with a contact form. Budget 3000. No blog."
    analysis = c.post("/api/analyze", json={"request": text}).json
    srs = c.post("/api/srs", json={"request": text, "category": analysis["category"], "analysis": analysis,
                                    "answers": analysis["suggestedAnswers"], "requestAnswers": analysis["suggestedAnswers"]}).json
    response = c.post("/api/export/docx", json=srs)
    assert response.status_code == 200 and response.data[:2] == b"PK"
    document = Document(io.BytesIO(response.data))
    headings = [p.text for p in document.paragraphs if p.style.name == "Heading 1"]
    assert "4. Functional Requirements" in headings and "15. Open Questions - To be Confirmed" in headings
    assert any("The website shall include a contact form." in cell.text for table in document.tables for row in table.rows for cell in row.cells)


def test_docx_export_rejects_garbage_and_control_chars():
    c = client()
    assert c.post("/api/export/docx", json={"nope": 1}).status_code == 400
    srs = {"title": "t\x00", "sections": [{"id": "1", "heading": "1. A\x0b", "paragraphs": ["x\x01"], "items": [{"id": "FR-1", "text": "a\x02", "source": "Original request", "priority": "high", "criteria": []}]}]}
    assert c.post("/api/export/docx", json=srs).status_code == 200
