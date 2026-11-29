import json

from pydantic import BaseModel, ValidationError

from app.agents.prompts import skill_prompt
from app.core.ai_provider import json_completion
from app.core.database import review, run


class EvidenceNarrative(BaseModel):
    executive_summary: str
    observations: list[str]
    missing_evidence: list[str]
    release_recommendation: str


def local(title, requirement, test_cases, results, notes):
    statuses = [str(result.get("status", "")).strip().lower() for result in results]
    passed = sum(status in {"pass", "passed", "approved"} for status in statuses)
    failed = sum(status in {"fail", "failed"} for status in statuses)
    blocked = statuses.count("blocked")
    other = len(results) - passed - failed - blocked
    return {
        "executive_summary": (
            f"Resultados suministrados: {passed} aprobados, {failed} fallidos, "
            f"{blocked} bloqueados y {other} en otros estados."
        ),
        "requirement": requirement or "Sin referencia",
        "test_case_count": len(test_cases),
        "execution_count": len(results),
        "metrics": {
            "passed": passed,
            "failed": failed,
            "blocked": blocked,
            "other": other,
            "pass_rate": round(passed / len(results) * 100, 1) if results else 0,
        },
        "observations": ["El porcentaje corresponde a filas aportadas, incluidas repeticiones y bloqueos."],
        "missing_evidence": [
            "Confirmar versión, entorno, fecha y responsable de cada resultado.",
            "Vincular resultados a casos y a su evidencia.",
        ],
        "notes": notes,
        "release_recommendation": "Pendiente de evaluar los criterios de salida de la versión candidata.",
    }


def execute(title, requirement, test_cases, results, notes=""):
    result = local(title, requirement, test_cases, results, notes)
    context = json.dumps({
        "title": title,
        "requirement": requirement,
        "test_cases": test_cases,
        "execution_results": results,
        "notes": notes,
        "official_metrics": result["metrics"],
    }, ensure_ascii=False)
    draft = json_completion(
        skill_prompt("evidence-generation", "release-readiness"), context, lambda: None
    )
    try:
        result.update(EvidenceNarrative.model_validate(draft).model_dump())
    except ValidationError:
        pass
    run_id = run("Evidence Generator", title, result, "manual")
    review("evidence_report", "Review evidence report: " + title, result, "manual")
    return {"run_id": run_id, "result": result}
