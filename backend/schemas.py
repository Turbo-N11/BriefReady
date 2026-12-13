from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class AnalysisPoint(StrictModel):
    id: str = Field(description="Stable identifier such as p1, p2.")
    label: Literal["confirmed", "unclear", "missing"] = Field(description="Evidence status of the point.")
    kind: Literal["deliverable", "feature", "constraint", "date", "responsibility", "design", "content", "integration", "scope", "decision"] = Field(description="Type of requirement or decision.")
    text: str = Field(description="Short plain-language statement of the point.")
    quote: str | None = Field(description="Exact substring of the original request for confirmed and unclear points; null for missing points.")
    rationale: str = Field(description="Why this point has this label, based only on the request.")
    priority: Literal["high", "medium", "low"] = Field(description="How blocking this point is for sizing the work.")


class ClientQuestion(StrictModel):
    id: str = Field(description="Stable identifier such as q1.")
    text: str = Field(description="One clear question for the client.")
    reason: str = Field(description="What decision this question unlocks.")
    priority: Literal["high", "medium", "low"] = Field(description="Question priority.")


class AnalysisResult(StrictModel):
    category: Literal["website", "app", "service"] = Field(description="Project category.")
    summary: str = Field(description="Two-sentence neutral summary. No assumptions.")
    points: list[AnalysisPoint] = Field(description="All identified points with evidence status.")
    questions: list[ClientQuestion] = Field(description="Short prioritised client questions.")
    suggestedAnswers: dict[str, str] = Field(description="Question ids whose answers are explicitly stated in the request, with the exact stated value. Empty object when nothing is stated.")


class SRSItem(StrictModel):
    id: str = Field(description="Requirement identifier such as FR-001 or NFR-002.")
    text: str = Field(description="Requirement or decision statement.")
    source: Literal["Original request", "Client answer", "To be confirmed"] = Field(description="Evidence source. Never infer a source.")
    priority: Literal["high", "medium", "low"] = Field(description="Requirement priority.")
    criteria: list[str] = Field(description="Testable acceptance criteria, or 'Answer required before this can be estimated.'")
    evidence: str | None = Field(description="Exact quote from the request that supports this item, or the question it answers. Null for To be confirmed items with no quote.")


class SRSSection(StrictModel):
    id: str = Field(description="Section number such as 4.")
    heading: str = Field(description="Exact section heading from the requested outline.")
    paragraphs: list[str] = Field(description="Short factual paragraphs. No invented facts.")
    items: list[SRSItem] = Field(description="Requirements or decisions in this section.")


class SRSResult(StrictModel):
    title: str = Field(description="Short document title.")
    subtitle: str = Field(description="One-line description of the document.")
    summary: str = Field(description="Executive summary using confirmed facts only.")
    sections: list[SRSSection] = Field(description="All fifteen sections in the requested order.")
    checklist: list[SRSItem] = Field(description="Deliverables checklist built only from confirmed items.")
    clientQuestions: list[str] = Field(description="Prioritised questions to send to the client.")


def schema_for(model):
    return model.model_json_schema()
