import io

from docx import Document

import app as flask_app


def client():
    return flask_app.app.test_client()


def payload_for(text):
    c = client()
    analysis = c.post("/api/analyze", json={"request": text}).json
    return {
        "request": text,
        "category": analysis["category"],
        "analysis": analysis,
        "answers": analysis["suggestedAnswers"],
        "requestAnswers": analysis["suggestedAnswers"],
    }


def test_srs_includes_estimate_and_risk_management():
    c = client()
    srs = c.post("/api/srs", json=payload_for("Build a website with a contact form. Budget 3000.")).json
    assert srs["estimate"]["method"].startswith("Function Point")
    assert srs["estimate"]["cost"]["low"] <= srs["estimate"]["cost"]["likely"] <= srs["estimate"]["cost"]["high"]
    assert srs["riskManagement"]["register"]
    assert all(risk["id"].startswith("R-") for risk in srs["riskManagement"]["register"])


def test_estimate_endpoint_recalculates_with_overrides():
    body = payload_for("Build a website with a contact form.")
    c = client()
    base = c.post("/api/estimate", json=body)
    assert base.status_code == 200
    base = base.json
    assert "estimate" in base and "riskManagement" in base

    higher_rate = c.post("/api/estimate", json={**body, "assumptions": {"blendedRate": 3000}}).json
    assert higher_rate["estimate"]["cost"]["likely"] > base["estimate"]["cost"]["likely"]
    assert higher_rate["estimate"]["inputs"]["blendedRate"] == 3000

    bigger_team = c.post("/api/estimate", json={**body, "assumptions": {"teamSize": 2}}).json
    assert bigger_team["estimate"]["duration"]["likely"] < base["estimate"]["duration"]["likely"]
    assert bigger_team["estimate"]["duration"]["teamSize"] == 2


def test_estimate_endpoint_validates_assumptions():
    body = payload_for("Build a website with a contact form.")
    c = client()
    assert c.post("/api/estimate", json={**body, "assumptions": {"blendedRate": 0}}).status_code == 400
    assert c.post("/api/estimate", json={**body, "assumptions": {"teamSize": -1}}).status_code == 400
    assert c.post("/api/estimate", json={**body, "assumptions": {"contingency": 2}}).status_code == 400
    assert c.post("/api/estimate", json={"request": "x"}).status_code == 400


def test_docx_export_includes_estimate_and_rmmm():
    c = client()
    srs = c.post("/api/srs", json=payload_for("Build a website with a contact form. Budget 3000.")).json
    response = c.post("/api/export/docx", json=srs)
    assert response.status_code == 200
    document = Document(io.BytesIO(response.data))
    headings = [paragraph.text for paragraph in document.paragraphs if paragraph.style.name == "Heading 1"]
    assert "Cost estimate" in headings
    assert "Risk management (RMMM)" in headings
    text = " ".join([paragraph.text for paragraph in document.paragraphs] + [cell.text for table in document.tables for row in table.rows for cell in row.cells])
    assert "Function-point breakdown" in text and "Risk register" in text
    assert "Top cost drivers" in text and "Share of UFP" in text
    assert "Estimate exceeds the stated budget" in text
