from typing import Any, Literal

from pydantic import BaseModel, Field, StringConstraints
from typing_extensions import Annotated

NonBlank = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class InventoryCase(BaseModel):
    id: NonBlank
    title: NonBlank
    stories: list[str] = Field(default_factory=list)
    automated: bool = False


class AnalysisRequest(BaseModel):
    source: Literal["manual", "jira", "azdo"]
    external_id: str = ""
    title: str = Field(min_length=2, max_length=300)
    description: str = Field(default="", max_length=30000)
    acceptance_criteria: list[NonBlank] = Field(default_factory=list, max_length=100)
    raw_item: dict[str, Any] = Field(default_factory=dict)
    related_items: list[dict[str, Any]] = Field(default_factory=list)
    inventory: list[InventoryCase] = Field(default_factory=list, max_length=2000)


class SearchRequest(BaseModel):
    project: str = ""
    query: str = ""
    top: int = Field(default=50, ge=1, le=100)


class Decision(BaseModel):
    reviewer_note: str = Field(default="", max_length=2000)


class DefectDraft(BaseModel):
    source: Literal["jira", "azdo"]
    external_id: NonBlank
    title: NonBlank
    environment: NonBlank
    build: NonBlank
    steps: NonBlank
    expected: NonBlank
    actual: NonBlank
    evidence: NonBlank
