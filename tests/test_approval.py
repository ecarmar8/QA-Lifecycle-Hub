from base64 import b64encode
from unittest.mock import AsyncMock

from fastapi.testclient import TestClient
import pytest

from app import main
from app.core import database


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DB", tmp_path / "qa.sqlite")
    monkeypatch.setenv("QA_REVIEWER_PASSWORD", "demo-password-for-tests")
    monkeypatch.setenv("QA_EXTERNAL_WRITES", "true")
    with TestClient(main.app, headers={"Authorization": "Basic " + b64encode(b"qa:demo-password-for-tests").decode()}) as client:
        yield client


def test_case_requires_approved_analysis_and_publishes_once(client, monkeypatch):
    publish = AsyncMock(return_value={"key": "QA-2"})
    monkeypatch.setattr(main, "publish", publish)
    database.save_import("jira", "QA-1", "Historia QA", {"raw_item": {"project": "QA"}, "related_items": []})
    assert client.post("/api/analysis/run", json={
        "source": "jira", "external_id": "QA-1", "title": "Historia QA", "acceptance_criteria": ["Criterio 1"],
    }).status_code == 200
    reviews = client.get("/api/reviews").json()
    case = next(item for item in reviews if item["kind"] == "publish_test_case")
    analysis = next(item for item in reviews if item["kind"] == "qa_analysis")
    path = f"/api/reviews/{case['id']}/approve"
    assert client.post(path, json={}).status_code == 409
    publish.assert_not_called()
    assert client.post(f"/api/reviews/{analysis['id']}/approve", json={}).status_code == 200
    assert client.post(path, json={}).json()["result"]["key"] == "QA-2"
    assert client.post(path, json={}).status_code == 409
    publish.assert_awaited_once()


def test_defect_requires_evidence_and_approval(client, monkeypatch):
    monkeypatch.setattr(main.jira, "issue", AsyncMock(return_value={"key": "QA-1", "fields": {"project": {"key": "QA"}}}))
    publish = AsyncMock(return_value={"key": "QA-3"})
    monkeypatch.setattr(main, "publish_defect", publish)
    draft = {"source": "jira", "external_id": "QA-1", "title": "Fallo en pago", "build": "42",
             "environment": "QA", "steps": "Enviar pago", "expected": "Aprobado", "actual": "Error"}
    assert client.post("/api/defects/propose", json=draft).status_code == 422
    response = client.post("/api/defects/propose", json={**draft, "evidence": "RUN-81"})
    assert response.status_code == 200
    publish.assert_not_called()
    rid = response.json()["review_id"]
    assert client.post(f"/api/reviews/{rid}/approve", json={}).json()["result"]["key"] == "QA-3"
    publish.assert_awaited_once()


def test_failed_write_needs_reconciliation(client, monkeypatch):
    from app.integrations.http import IntegrationError

    publish = AsyncMock(side_effect=IntegrationError("No response"))
    monkeypatch.setattr(main, "publish_defect", publish)
    rid = database.review("publish_defect", "Fallo", {"source": "jira"}, "jira:QA-1")
    path = f"/api/reviews/{rid}/approve"
    assert client.post(path, json={}).status_code == 502
    assert database.get_review(rid)["status"] == "needs_reconciliation"
    assert client.post(path, json={}).status_code == 409
    publish.assert_awaited_once()


def test_external_writes_are_disabled_by_default(client, monkeypatch):
    monkeypatch.delenv("QA_EXTERNAL_WRITES")
    publish = AsyncMock()
    monkeypatch.setattr(main, "publish_defect", publish)
    rid = database.review("publish_defect", "Fallo", {"source": "jira"}, "jira:QA-1")
    assert client.post(f"/api/reviews/{rid}/approve", json={}).status_code == 403
    assert database.get_review(rid)["status"] == "pending"
    publish.assert_not_called()


def test_specialist_case_enters_approval_queue(client, monkeypatch):
    import json

    from app.agents import specialists

    monkeypatch.setattr(specialists, "AI_PROVIDER", "anthropic")
    monkeypatch.setattr(specialists, "ANTHROPIC_API_KEY", "simulated")

    def completion(system, prompt, fallback):
        context = json.loads(prompt)
        if "name: test-design\n" in system:
            assert "risk-analysis" in context["previous_findings"]
            case = {
                "reference": "CA-01", "title": "Conciliar el total de la factura",
                "type": "Funcional", "preconditions": "Factura de 100 COP",
                "steps": "Confirmar factura y consultar el saldo",
                "expected_result": "Saldo de 100 COP", "priority": "High",
            }
            return {"findings": [], "test_cases": [case, {**case, "reference": "CA-99", "title": "Caso sin criterio"}]}
        if "name: traceability\n" in system:
            assert "TC-003" in context["allowed_references"]
        return {"findings": []}

    monkeypatch.setattr(specialists, "json_completion", completion)
    response = client.post("/api/analysis/run", json={
        "source": "manual", "title": "Facturar pedido",
        "acceptance_criteria": ["Confirmar el total de la factura"],
    })
    assert response.status_code == 200
    result = response.json()["result"]
    assert len(result["test_scenarios"]) == 3
    assert result["traceability"][0]["test_case_ids"] == ["TC-001", "TC-003"]
    reviews = client.get("/api/reviews").json()
    assert any(item["kind"] == "test_case" and item["title"] == "Conciliar el total de la factura"
               and item["status"] == "pending" for item in reviews)


def test_evidence_metrics_remain_tied_to_submitted_rows(client, monkeypatch):
    from app.agents import evidence

    def completion(system, prompt, fallback):
        assert "name: evidence-generation\n" in system
        assert "name: release-readiness\n" in system
        return {
            "executive_summary": "Ejecución parcial", "observations": [],
            "missing_evidence": ["Build candidato"],
            "release_recommendation": "Evidencia insuficiente",
            "metrics": {"passed": 100},
        }

    monkeypatch.setattr(evidence, "json_completion", completion)
    response = client.post("/api/evidence", json={
        "title": "Cierre de pruebas",
        "execution_results": [{"status": "passed"}, {"status": "blocked"}, {"status": "failed"}],
    })
    assert response.status_code == 200
    result = response.json()["result"]
    assert result["metrics"] == {"passed": 1, "failed": 1, "blocked": 1, "other": 0, "pass_rate": 33.3}
    assert result["release_recommendation"] == "Evidencia insuficiente"
