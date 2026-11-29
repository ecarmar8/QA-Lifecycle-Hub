from collections import defaultdict
import re

from app.agents.specialists import analyze_with_specialists
from app.core.database import review, run

QUALITY_ATTRIBUTES = (
    ("Rendimiento", r"latencia|latency|p95|p99|throughput|concurren|response time|tiempo de respuesta",
     "Medir latencia y tasa de errores con la carga, duración y volumen acordados.",
     "Comparar la medición con el umbral aprobado para esa carga."),
    ("Accesibilidad", r"accesibilidad|accessibility|wcag|teclado|screen reader|lector de pantalla",
     "Completar el flujo con teclado y verificar foco, etiquetas y anuncios con lector de pantalla.",
     "El flujo satisface los criterios de accesibilidad aplicables acordados."),
    ("Resiliencia", r"reintento|retry|timeout|caída|outage|recover|recuperación|idempoten",
     "Simular una interrupción controlada de la dependencia y verificar recuperación y estado final.",
     "La recuperación respeta la política acordada y mantiene la consistencia de los datos."),
    ("Compatibilidad", r"navegador|browser|dispositivo|device|responsive",
     "Repetir el flujo en la matriz de dispositivos y navegadores aprobada.",
     "El resultado funcional se conserva en cada combinación soportada."),
)

RISK_SIGNALS = (
    (r"pago|payment|transfer|refund|reembolso|factur|invoice|ledger",
     "Procesamiento financiero incorrecto", "Conciliar referencia, importe y estado entre la operación y el registro final."),
    (r"rol\b|roles\b|permiso|permission|authoriz|autoriz",
     "Acceso fuera del rol previsto", "Comparar los resultados del flujo con la matriz de permisos aprobada."),
    (r"reintento|retry|duplicad|duplicate|timeout|idempoten",
     "Estado inconsistente tras un reintento", "Verificar el estado final y el número de operaciones registradas."),
)


def criterion_parts(value):
    match = re.fullmatch(
        r"(?:given|dado|dada)\s+(.+?)\s+(?:when|cuando)\s+(.+?)\s+(?:then|entonces)\s+(.+)",
        value, re.IGNORECASE,
    )
    if match:
        return tuple(part.strip(" ,;") for part in match.groups())
    return ("Confirmar datos y precondiciones con el equipo.",
            "Ejecutar el flujo de la historia con los datos acordados.", value)


def local(req):
    ref = req.external_id or req.title
    criteria = [{"id": f"CA-{n:02}", "text": value} for n, value in enumerate(req.acceptance_criteria, 1)]
    text = "\n".join([req.title, req.description, *req.acceptance_criteria])
    questions = [] if criteria else ["¿Cuáles son los criterios de aceptación verificables de esta historia?"]
    dependencies = [
        {"item": item, "classification": "Vínculo explícito", "impact": "Validar su efecto en la cobertura."}
        for item in req.related_items
    ]
    linked_ids = {str(item.get("key") or item.get("url", "").rstrip("/").split("/")[-1]).upper()
                  for item in req.related_items}
    inferred = set(re.findall(r"\b[A-Z][A-Z0-9]+-\d+\b", text)) - linked_ids - {ref.upper()}
    dependencies.extend({"item": {"key": key}, "classification": "Referencia inferida",
                         "impact": "Confirmar tipo, dirección e impacto con el equipo."}
                        for key in sorted(inferred))
    cases = []
    risks = []
    trace = defaultdict(list)

    def add_case(title, kind, setup, action, expected, references, priority):
        case_id = f"TC-{len(cases) + 1:03}"
        cases.append(dict(id=case_id, title=title, type=kind, preconditions=setup, steps=action,
                          expected_result=expected, priority=priority,
                          requirement_reference=f"{ref} / {', '.join(references)}"))
        for reference in references:
            trace[reference].append(case_id)

    for criterion in criteria:
        value = criterion["text"]
        setup, action, expected = criterion_parts(value)
        add_case(f"Validar {criterion['id']}", "Funcional", setup, action, expected, [criterion["id"]], "High")
        if re.search(r"mínim|máxim|minimum|maximum|límite|limit|at least|hasta", value, re.I):
            add_case(f"Valores límite de {criterion['id']}", "Funcional · límites",
                     "Confirmar límites, unidades e inclusión de los extremos.",
                     "Probar cada límite y los valores inmediatamente anterior y posterior.",
                     f"Se aplica la regla aprobada para {criterion['id']}: {value}", [criterion["id"]], "High")
        if re.search(r"obligatori|required|inválid|invalid|rechaz|reject", value, re.I):
            add_case(f"Validación negativa de {criterion['id']}", "Funcional · negativo",
                     "Identificar el dato y la regla de validación.",
                     "Omitir el dato obligatorio o usar un valor inválido según el criterio.",
                     f"Se aplica el comportamiento especificado o se aclara la respuesta esperada para {criterion['id']}.",
                     [criterion["id"]], "High")

    for pattern, risk, check in RISK_SIGNALS:
        if not re.search(pattern, text, re.I):
            continue
        risk_id = f"R-{len(risks) + 1:02}"
        risks.append(dict(id=risk_id, risk=risk, impact="Alto (propuesto)", likelihood="Por validar", mitigation=check))
        add_case(risk, "Funcional · riesgo", "Confirmar la regla de negocio y preparar datos representativos.",
                 check, "El estado y resultado coinciden con la regla aprobada.", [risk_id], "High")

    for name, pattern, action, expected in QUALITY_ATTRIBUTES:
        if not re.search(pattern, text, re.I):
            continue
        refs = [c["id"] for c in criteria if re.search(pattern, c["text"], re.I)]
        if not refs:
            refs = ["HISTORIA"]
        questions.append(f"¿Qué condiciones, métricas o criterios de aceptación aplican a {name.lower()}?")
        add_case(f"Validar {name.lower()}", f"No funcional · {name}", "Acordar condiciones y preparar un entorno representativo.",
                 action, expected, refs, "Medium")

    for dependency in dependencies:
        key = dependency["item"].get("key") or dependency["item"].get("url") or "vínculo"
        if dependency["classification"] == "Vínculo explícito":
            add_case(f"Validar integración con {key}", "Funcional · integración",
                     "Confirmar el contrato y la dirección de la relación.",
                     "Verificar el intercambio y comprobar el estado de ambos lados.",
                     "Los resultados coinciden con el contrato aprobado.", [str(key)], "Medium")

    impacted = linked_ids | inferred | {ref.upper()}
    regression = []
    covered_stories = set()
    for case in getattr(req, "inventory", []):
        matches = impacted.intersection(story.upper() for story in case.stories)
        if matches:
            covered_stories.update(matches)
            regression.append(f"{case.id} · {case.title} · Revisar si requiere actualización y ejecutar · "
                              f"Vínculos: {', '.join(sorted(matches))} · "
                              f"{'Automatizado' if case.automated else 'Manual'}")
    if not regression:
        regression.append("El inventario suministrado no contiene casos trazados a la historia ni a sus relaciones.")
    for story in sorted(impacted - covered_stories):
        regression.append(f"{story} · Revisar brecha de cobertura y decidir qué casos incorporar.")
    automation = []
    for case in cases:
        if case["type"].startswith("No funcional"):
            tool = "Herramienta especializada o revisión manual según el atributo"
        elif re.search(r"\bapi\b|endpoint|http\b", text, re.I):
            tool = "Postman para contratos API; Playwright si existe flujo de interfaz"
        else:
            tool = "Playwright si hay interfaz estable y el flujo es repetible"
        automation.append({"case": case["id"], "candidate": tool,
                           "decision": "Validar frecuencia, datos, estabilidad, oráculo y costo de mantenimiento."})
    return {
        "executive_summary": f"Borrador de {len(cases)} casos para {ref}. Validar en refinamiento.",
        "requirement_analysis": {
            "title": req.title, "source": req.source, "external_id": req.external_id,
            "description": req.description, "acceptance_criteria": criteria,
            "revision": getattr(req, "raw_item", {}).get("rev") or getattr(req, "raw_item", {}).get("updated"),
            "refinement": "Pendiente de revisión humana",
        },
        "ambiguities": questions, "dependencies": dependencies, "risks": risks,
        "test_scenarios": cases, "regression_recommendations": regression,
        "automation_candidates": automation, "possible_defects": risks,
        "traceability": [{"requirement": ref, "reference": key, "test_case_ids": value} for key, value in trace.items()],
        "evidence_checklist": ["Revisión de la historia", "Build y entorno", "Datos de prueba",
                               "Resultado esperado y observado", "Evidencia de ejecución"],
    }


def execute(req):
    result = local(req)
    result["specialist_findings"] = analyze_with_specialists(req, result)
    source = f"{req.source}:{req.external_id}"
    run_id = run("QA Orchestrator", req.title, result, source)
    analysis_id = review("qa_analysis", f"Revisar análisis: {req.title}", result, source)
    for case in result["test_scenarios"]:
        kind = "publish_test_case" if req.source != "manual" else "test_case"
        review(kind, case["title"], {
            "source": req.source, "external_id": req.external_id,
            "project": req.raw_item.get("project"), "requirement_title": req.title,
            "case": case, "analysis_review_id": analysis_id,
        }, source)
    return {"run_id": run_id, "result": result}
