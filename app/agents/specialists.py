import json
from concurrent.futures import ThreadPoolExecutor
from typing import Literal

from pydantic import BaseModel, Field, StringConstraints, ValidationError
from typing_extensions import Annotated

from app.agents.prompts import skill_prompt
from app.core.ai_provider import json_completion
from app.core.config import AI_PROVIDER, ANTHROPIC_API_KEY

PHASES = (
    ("qa-strategy", "requirements-analysis", "dependency-analysis", "risk-analysis"),
    ("test-design", "nonfunctional-testing"),
    ("regression-analysis", "automation-strategy", "traceability", "execution-planning", "release-readiness"),
)
DESIGN_ROLES = {"test-design", "nonfunctional-testing"}
CaseText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=4000)]


class Finding(BaseModel):
    reference: str
    finding: str = Field(min_length=1, max_length=1500)
    next_check: str = Field(min_length=1, max_length=1500)


class DraftCase(BaseModel):
    reference: str
    title: CaseText
    type: CaseText
    preconditions: CaseText
    steps: CaseText
    expected_result: CaseText
    priority: Literal["High", "Medium", "Low"]


class Findings(BaseModel):
    findings: list[Finding] = Field(max_length=12)


def analyze_role(role, context, references):
    contract = 'Return {"findings":[{"reference":"HISTORIA","finding":"...","next_check":"..."}]}.'
    if role in DESIGN_ROLES:
        contract += (
            ' Also include "test_cases": [] with up to 12 new cases containing '
            'title, type, preconditions, steps, expected_result, priority, and reference.'
        )
    raw = json_completion(
        skill_prompt(role) + "\n" + contract +
        " Use only allowed references and prioritize the most relevant results.",
        context,
        lambda: None,
    )
    try:
        findings = Findings.model_validate(raw)
    except ValidationError:
        return {"status": "Sin respuesta válida", "findings": []}, []

    result = {
        "status": "Pendiente de revisión",
        "findings": [entry.model_dump() for entry in findings.findings if entry.reference in references],
    }
    drafts = []
    if role in DESIGN_ROLES and isinstance(raw.get("test_cases"), list):
        for item in raw["test_cases"][:12]:
            try:
                case = DraftCase.model_validate(item)
            except ValidationError:
                continue
            if case.reference in references and (
                case.type.casefold().startswith("no funcional") == (role == "nonfunctional-testing")
            ):
                drafts.append(case)
    return result, drafts


def append_cases(baseline, drafts):
    requirement = baseline["requirement_analysis"]
    story = requirement["external_id"] or requirement["title"]
    cases = baseline["test_scenarios"]
    trace = {entry["reference"]: entry for entry in baseline["traceability"]}
    existing_titles = {case["title"].casefold() for case in cases}
    added = 0
    for draft in drafts:
        title = draft.title.casefold()
        if title in existing_titles:
            continue
        existing_titles.add(title)
        case_id = f"TC-{len(cases) + 1:03}"
        cases.append(dict(
            draft.model_dump(exclude={"reference"}),
            id=case_id,
            requirement_reference=f"{story} / {draft.reference}",
        ))
        entry = trace.get(draft.reference)
        if entry is None:
            entry = {"requirement": story, "reference": draft.reference, "test_case_ids": []}
            baseline["traceability"].append(entry)
            trace[draft.reference] = entry
        entry["test_case_ids"].append(case_id)
        added += 1
    if added:
        baseline["executive_summary"] = (
            f"Borrador de {len(cases)} casos para {story}, incluidos {added} de los especialistas. "
            "Pendiente de revisión."
        )


def analyze_with_specialists(requirement, baseline):
    if AI_PROVIDER != "anthropic" or not ANTHROPIC_API_KEY:
        return {}

    references = (
        {"HISTORIA"}
        | {entry["reference"] for entry in baseline["traceability"]}
        | {item["id"] for item in baseline["requirement_analysis"]["acceptance_criteria"]}
    )
    output = {}
    with ThreadPoolExecutor(max_workers=4) as pool:
        for phase in PHASES:
            context = json.dumps({
                "requirement": requirement.model_dump(exclude={"raw_item"}),
                "allowed_references": sorted(references),
                "baseline": baseline,
                "previous_findings": output,
            }, ensure_ascii=False)
            jobs = {role: pool.submit(analyze_role, role, context, references) for role in phase}
            for role in phase:
                result, drafts = jobs[role].result()
                output[role] = result
                append_cases(baseline, drafts)
            references.update(case["id"] for case in baseline["test_scenarios"])
    return output
